"""Volet IA : évaluation sur l'échantillon de référence relevé à la main (responsable : Lux_ou).

1. Taux de prix correctement lus par l'OCR (mission 5) : prix_lu (table verifications) = prix_affiche relevé.
2. Matrice de confusion de la détection des annonces suspectes :
   - vérité (relevé à la main) : suspecte si prix_affiche != prix saisi, ou si photo_suspecte = oui ;
   - prédiction (Vigie) : annonce présente dans la table suspects (motif prix ou photo) ;
   - précision = VP / (VP + FP) : parmi les annonces signalées, la part qui l'est à raison ;
   - rappel    = VP / (VP + FN) : parmi les annonces vraiment suspectes, la part que la Vigie a trouvée.
Usage :  python -m ia.evaluation      (tableaux Markdown à coller dans resultats.md)
"""
import csv
import re
import sys

from ia.pretraitements import RACINE


def lire_reference(chemin=RACINE / "reference.csv"):
    with open(chemin, encoding="utf-8") as f:
        return [l for l in csv.DictReader(f) if (l.get("prix_affiche") or "").strip()]


def matrice(verites, predictions):
    """verites, predictions : {annonce: bool suspecte}. Renvoie VP, FP, FN, VN, précision, rappel."""
    vp = sum(1 for a in verites if verites[a] and predictions.get(a))
    fp = sum(1 for a in verites if not verites[a] and predictions.get(a))
    fn = sum(1 for a in verites if verites[a] and not predictions.get(a))
    vn = sum(1 for a in verites if not verites[a] and not predictions.get(a))
    precision = vp / (vp + fp) if vp + fp else None
    rappel = vp / (vp + fn) if vp + fn else None
    return {"VP": vp, "FP": fp, "FN": fn, "VN": vn, "precision": precision, "rappel": rappel}


def evaluer(base, reference):
    saisis = {l["annonce"]: l["prix"] for l in base.lignes(
        "SELECT annonce, prix FROM annonces a WHERE collecte_le = (SELECT MAX(collecte_le) FROM annonces WHERE annonce = a.annonce)")}
    lus = {l["annonce"]: l["prix_lu"] for l in base.lignes(
        "SELECT annonce, prix_lu FROM verifications v WHERE date = (SELECT MAX(date) FROM verifications WHERE annonce = v.annonce)")}
    signalees = {l["annonce"] for l in base.lignes(
        "SELECT DISTINCT annonce FROM suspects s WHERE substr(date, 1, 10) = (SELECT substr(MAX(date), 1, 10) FROM suspects)")}
    bons = total = 0
    verites, predictions = {}, {}
    for l in reference:
        a = l["annonce"].strip()
        affiche = int(re.sub(r"\D", "", l["prix_affiche"]))
        if a in lus:
            total += 1
            bons += lus[a] == affiche
        verites[a] = affiche != saisis.get(a) or (l.get("photo_suspecte") or "").strip().lower() == "oui"
        predictions[a] = a in signalees
    return {"ocr_bons": bons, "ocr_total": total, **matrice(verites, predictions)}


def main():
    from vigie.base import Base
    from vigie.config import Config

    reference = lire_reference()
    if len(reference) < 30:
        sys.exit(f"Seulement {len(reference)} prix relevés à la main dans reference.csv (30 au moins exigés).")
    r = evaluer(Base(Config().base_sqlite), reference)
    pct = lambda x: "-" if x is None else f"{x:.0%}"  # noqa: E731
    print(f"Taux de prix correctement lus par l'OCR : {r['ocr_bons']} / {r['ocr_total']} "
          f"({pct(r['ocr_bons'] / r['ocr_total'] if r['ocr_total'] else None)})\n")
    print("| | Prédite suspecte | Prédite conforme |\n|---|---|---|")
    print(f"| **Vraiment suspecte** | {r['VP']} (VP) | {r['FN']} (FN) |")
    print(f"| **Vraiment conforme** | {r['FP']} (FP) | {r['VN']} (VN) |")
    print(f"\nPrécision : {pct(r['precision'])} ; rappel : {pct(r['rappel'])}")


if __name__ == "__main__":
    main()

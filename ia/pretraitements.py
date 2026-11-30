"""Volet IA : qualité de la lecture des prix (responsable : Lux_ou).

Une capture (mission 3) montre deux prix possibles :
- dans la colonne d'informations, la ligne « Prix : 15 000 FCFA » (c'est le prix saisi, écrit en HTML) ;
- sur certaines annonces, un BANDEAU promotionnel « PROMO 13 000 FCFA » dessiné sur la photo (canvas ou
  intégré à l'image). C'est ce prix-là que l'acheteur retient, et il peut différer du prix saisi.
Le prix lu (« prix affiché ») est donc celui du bandeau s'il y en a un, sinon celui de la ligne « Prix ».

Prétraitements comparés (au moins 3 exigés), appliqués à chaque zone avant Tesseract :
  aucun                  niveaux de gris seulement (témoin)
  recadrage              recadrage sur le bandeau (zone de pixels jaunes du bandeau), sinon zone entière
  agrandissement         image agrandie 3 fois (Tesseract lit mal les petits caractères)
  binarisation           noir et blanc : texte sombre gardé, fond rayé du bandeau effacé
  combine                recadrage, puis agrandissement, puis binarisation

Évaluation sur l'échantillon de référence (reference.csv, prix relevés À LA MAIN par le groupe) :
    python -m ia.pretraitements            -> tableau des taux + ia/meilleur_pretraitement.json
La Vigie (vigie/ocr.py) utilise ensuite automatiquement le prétraitement qui a le meilleur taux.
"""
import csv
import json
import os
import re
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageOps

RACINE = Path(__file__).resolve().parent.parent
FICHIER_MEILLEUR = RACINE / "ia" / "meilleur_pretraitement.json"
PAR_DEFAUT = "combine"

# ----------------------------------------------------------------------------------- Tesseract
def configurer_tesseract():
    import pytesseract
    chemin = os.environ.get("TESSERACT_CMD") or shutil.which("tesseract")
    if not chemin and Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe").exists():
        chemin = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if chemin:
        pytesseract.pytesseract.tesseract_cmd = chemin
    return pytesseract


def lire_texte(image, psm=6, liste_blanche=None):
    pt = configurer_tesseract()
    config = f"--psm {psm}" + (f" -c tessedit_char_whitelist={liste_blanche}" if liste_blanche else "")
    return pt.image_to_string(image, lang="eng", config=config)


# ----------------------------------------------------------------------------------- prix
RE_MONTANT = re.compile(r"(\d[\d \u00a0\u202f.,]{1,9}\d|\d{3,7})\s*F\s*[CG]\s*F?\s*A", re.IGNORECASE)
RE_PRIX_PAGE = re.compile(r"Prix\s*[:;.]?\s*" + RE_MONTANT.pattern, re.IGNORECASE)


def montant(texte_nombre):
    chiffres = re.sub(r"\D", "", texte_nombre)
    if not chiffres:
        return None
    valeur = int(chiffres)
    return valeur if 100 <= valeur <= 1_000_000 else None


def montants(texte):
    return [m for m in (montant(x.group(1)) for x in RE_MONTANT.finditer(texte)) if m]


def prix_de_la_page(texte):
    m = RE_PRIX_PAGE.search(texte)
    return montant(m.group(1)) if m else None


# ----------------------------------------------------------------------------------- zones et prétraitements
def zones(capture: Image.Image):
    """Bloc de l'annonce capturé par la mission 3 : photo à gauche (avec l'éventuel bandeau), infos à droite.
    Proportions de la mise en page actuelle (dépend de la structure du site : question 6 du rapport)."""
    l, h = capture.size
    return {"visuel": capture.crop((0, 0, int(l * 0.58), int(h * 0.60))),
            "infos": capture.crop((int(l * 0.58), 0, l, int(h * 0.60)))}


def est_jaune_bandeau(p):
    """Jaune vif du bandeau (#FFCC00) ou de ses rayures claires (#FFE46E)."""
    r, v, b = p[:3]
    return r > 235 and 185 < v < 235 and b < 130


def boite_bandeau(image, pas=2):
    """Rectangle du bandeau promotionnel, ou None. Un bandeau est une zone jaune vif, nettement plus large
    que haute et bien remplie : cela écarte les livres ou formes jaunâtres des photos."""
    rvb = image.convert("RGB")
    px = rvb.load()
    points = [(x, y) for y in range(0, rvb.height, pas) for x in range(0, rvb.width, pas) if est_jaune_bandeau(px[x, y])]
    if len(points) < 150:
        return None
    xs, ys = sorted(p[0] for p in points), sorted(p[1] for p in points)
    # 2 % des points de chaque côté ignorés : quelques pixels jaunes isolés ne doivent pas agrandir la boîte
    k = len(points) // 50
    x0, x1, y0, y1 = xs[k], xs[-1 - k], ys[k], ys[-1 - k]
    largeur, hauteur = x1 - x0, y1 - y0
    densite = len(points) * pas * pas / max(largeur * hauteur, 1)
    if hauteur == 0 or not (1.6 <= largeur / hauteur <= 6) or densite < 0.30:
        return None
    marge = 8
    return (max(x0 - marge, 0), max(y0 - marge, 0), min(x1 + marge, rvb.width), min(y1 + marge, rvb.height))


def texte_sombre(image, seuil=(120, 130, 170)):
    """Binarisation par la couleur : le texte du bandeau est bleu nuit (#1B2A4A) ; tout ce qui n'est pas
    sombre (jaune, rayures, photo claire) devient blanc."""
    rvb = image.convert("RGB")
    r, v, b = rvb.split()
    masque = [r.point(lambda x: 255 if x < seuil[0] else 0), v.point(lambda x: 255 if x < seuil[1] else 0),
              b.point(lambda x: 255 if x < seuil[2] else 0)]
    sombre = ImageChops.multiply(ImageChops.multiply(masque[0], masque[1]), masque[2])
    return ImageOps.invert(sombre.convert("L"))


def p_aucun(image):
    return ImageOps.grayscale(image)


def p_recadrage(image):
    boite = boite_bandeau(image)
    return ImageOps.grayscale(image.crop(boite) if boite else image)


def p_agrandissement(image, facteur=3):
    gris = ImageOps.grayscale(image)
    return gris.resize((gris.width * facteur, gris.height * facteur), Image.Resampling.LANCZOS)


def p_binarisation(image):
    return texte_sombre(image)


def p_combine(image):
    """Recadrage sur le bandeau, agrandissement x3, binarisation. Pour le bandeau lui-même, la lecture
    utilise en plus le redressement et le vote : voir lire_bandeau_par_vote."""
    boite = boite_bandeau(image)
    image = image.crop(boite) if boite else image
    grand = image.convert("RGB").resize((image.width * 3, image.height * 3), Image.Resampling.LANCZOS)
    return texte_sombre(grand)


PRETRAITEMENTS = {"aucun": p_aucun, "recadrage": p_recadrage, "agrandissement": p_agrandissement,
                  "binarisation": p_binarisation, "combine": p_combine}
ANGLES_REDRESSEMENT = (0, -3, 3)     # degrés : le bandeau est dessiné légèrement penché
FACTEURS = (2, 3, 4)
LISTE_BLANCHE = "0123456789PROMFCA"  # seuls caractères possibles sur un bandeau : évite « l » ou « I » pour 1


def lire_bandeau_par_vote(image_rvb):
    """Le « 1 » du bandeau est souvent lu « 4 » (rayures, inclinaison). Plutôt que de faire confiance à une
    seule lecture, on lit le bandeau recadré sous 18 variantes (agrandi x2, x3, x4 ; en gris ou binarisé ;
    redressé de -3°, 0°, +3°) et on garde le montant le plus souvent lu (vote majoritaire)."""
    from collections import Counter

    pt = configurer_tesseract()
    votes = Counter()
    for facteur in FACTEURS:
        grand = image_rvb.resize((image_rvb.width * facteur, image_rvb.height * facteur), Image.Resampling.LANCZOS)
        for variante in (grand.convert("L"), texte_sombre(grand)):
            for angle in ANGLES_REDRESSEMENT:
                img = variante.rotate(angle, expand=True, fillcolor=255) if angle else variante
                texte = pt.image_to_string(img, lang="eng", config=f"--psm 6 -c tessedit_char_whitelist={LISTE_BLANCHE}")
                trouves = montants(texte)
                if trouves:
                    votes[trouves[0]] += 1
    return votes.most_common(1)[0][0] if votes else None


def meilleur_pretraitement():
    if FICHIER_MEILLEUR.exists():
        return json.loads(FICHIER_MEILLEUR.read_text(encoding="utf-8"))["meilleur"]
    return PAR_DEFAUT


# ----------------------------------------------------------------------------------- lecture d'une capture
def lire_prix_affiche(chemin_capture, nom_pretraitement):
    """Renvoie (prix lu, bandeau détecté, texte brut). Bandeau prioritaire sur la ligne « Prix »."""
    f = PRETRAITEMENTS[nom_pretraitement]
    with Image.open(chemin_capture) as capture:
        z = zones(capture.convert("RGB"))
        boite = boite_bandeau(z["visuel"])
        bandeau = boite is not None
        image_visuel = f(z["visuel"])
        if nom_pretraitement == "combine" and bandeau:
            promo = lire_bandeau_par_vote(z["visuel"].crop(boite).convert("RGB"))
            texte_visuel = f"[bandeau, vote sur 18 lectures] {promo}"
        else:
            texte_visuel = lire_texte(image_visuel, psm=6 if bandeau and nom_pretraitement == "recadrage" else 11)
            promo = (montants(texte_visuel) or [None])[0]
        texte_infos = lire_texte(p_aucun(z["infos"]) if nom_pretraitement == "binarisation" else f(z["infos"]), psm=6)
    if promo:
        return promo, True, texte_visuel + "\n" + texte_infos
    return prix_de_la_page(texte_infos), bandeau, texte_visuel + "\n" + texte_infos


def lire_controle_visuel(chemin_canvas):
    """Jeton du canvas « Contrôle visuel : XXXXXXXX » (8 caractères hexadécimaux)."""
    with Image.open(chemin_canvas) as im:
        gris = p_agrandissement(im.convert("RGB"), 4)          # texte gris (#555) sur fond blanc, agrandi x4
    texte = lire_texte(gris, psm=7)
    if ":" not in texte:
        return None
    brut = texte.rsplit(":", 1)[1].strip()
    # police à chasse fixe : le zéro barré est souvent lu « @ » ou « O » ; le jeton est hexadécimal (0-9, A-F)
    brut = brut.translate(str.maketrans({"@": "0", "O": "0", "o": "0", "Q": "0", "I": "1", "l": "1"}))
    jeton = re.sub(r"[^0-9A-F]", "", brut.split()[0] if brut.split() else "")
    return jeton if len(jeton) == 8 else None


# ----------------------------------------------------------------------------------- évaluation
def charger_reference(chemin=RACINE / "reference.csv"):
    with open(chemin, encoding="utf-8") as f:
        lignes = [l for l in csv.DictReader(f) if (l.get("prix_affiche") or "").strip()]
    return {l["annonce"].strip(): int(re.sub(r"\D", "", l["prix_affiche"])) for l in lignes}


def evaluer(captures, reference):
    """{prétraitement: (prix bien lus, total)} sur les annonces de la référence qui ont une capture."""
    resultats = {}
    for nom in PRETRAITEMENTS:
        bons = total = 0
        for annonce, attendu in reference.items():
            if annonce not in captures:
                continue
            total += 1
            lu, _, _ = lire_prix_affiche(captures[annonce], nom)
            bons += lu == attendu
        resultats[nom] = (bons, total)
    return resultats


def main():
    from vigie.base import Base
    from vigie.config import Config

    reference = charger_reference()
    if len(reference) < 30:
        sys.exit(f"reference.csv : {len(reference)} prix relevés à la main ; il en faut au moins 30 "
                 "(voir python -m ia.echantillon).")
    base = Base(Config().base_sqlite)
    captures = {l["annonce"]: l["chemin"] for l in base.lignes(
        "SELECT annonce, chemin FROM captures c WHERE date = (SELECT MAX(date) FROM captures WHERE annonce = c.annonce)")}
    resultats = evaluer(captures, reference)
    print("| Prétraitement | Prix correctement lus | Taux |\n|---|---|---|")
    for nom, (bons, total) in resultats.items():
        print(f"| {nom} | {bons} / {total} | {bons / total:.0%} |" if total else f"| {nom} | 0 / 0 | - |")
    meilleur = max(resultats, key=lambda n: (resultats[n][0], n == PAR_DEFAUT))
    FICHIER_MEILLEUR.write_text(json.dumps({"meilleur": meilleur, "resultats": resultats}, indent=2), encoding="utf-8")
    print(f"\nMeilleur prétraitement : {meilleur} (enregistré dans {FICHIER_MEILLEUR.name}, utilisé par vigie/ocr.py)")


if __name__ == "__main__":
    main()

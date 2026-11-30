"""Mission 5 : lecture des captures avec Tesseract (responsable : Lux_ou).

Pour la dernière capture de chaque annonce (mission 3, normalement celle du jour) :
1. lire le prix affiché avec le MEILLEUR prétraitement trouvé par le volet IA (ia/meilleur_pretraitement.json,
   sinon « combine ») : prix du bandeau promotionnel s'il y en a un, sinon la ligne « Prix : ... FCFA » ;
2. le comparer au prix saisi (table annonces, mission 2) -> table verifications(annonce, prix_saisi,
   prix_lu, ecart, statut) avec statut conforme / suspect / illisible ;
3. annonce suspecte si le prix lu diffère du prix saisi -> table suspects (motif 'prix') ;
4. lire le jeton du canvas « Contrôle visuel » (image enregistrée par la mission 3) -> table controles,
   source 'rendu' : ce jeton n'existe que dans le rendu visuel de la page.
Tesseract doit être installé sur la machine (README) ; sinon l'étape s'arrête avec un message clair.
"""
import logging
from pathlib import Path

from PIL import Image

from ia.pretraitements import configurer_tesseract, lire_controle_visuel, lire_prix_affiche, meilleur_pretraitement

from .base import aujourdhui, maintenant

log = logging.getLogger("vigie.ocr")


def statut(prix_saisi, prix_lu):
    if prix_lu is None:
        return "illisible"
    return "conforme" if prix_lu == prix_saisi else "suspect"


def executer(ctx) -> dict:
    pt = configurer_tesseract()
    try:
        pt.get_tesseract_version()
    except Exception as e:
        raise RuntimeError("Tesseract introuvable : l'installer (voir README) ou définir TESSERACT_CMD") from e

    jour, horodatage = aujourdhui(), maintenant()
    nom = meilleur_pretraitement()
    captures = ctx.base.lignes("""
        SELECT c.annonce, c.chemin, c.date AS date_capture, a.prix AS prix_saisi FROM captures c
        JOIN annonces a ON a.annonce = c.annonce
             AND a.collecte_le = (SELECT MAX(collecte_le) FROM annonces WHERE annonce = c.annonce)
        WHERE c.date = (SELECT MAX(date) FROM captures WHERE annonce = c.annonce)
        ORDER BY c.annonce""")
    bilan = {"pretraitement": nom, "captures": len(captures), "conformes": 0, "suspectes": 0, "illisibles": 0,
             "bandeaux": 0, "jetons_rendu": 0}
    # une seconde exécution le même jour remplace les résultats du jour (pas de doublon)
    ctx.base.execute("DELETE FROM verifications WHERE date LIKE ?", (jour + "%",))
    ctx.base.execute("DELETE FROM suspects WHERE motif = 'prix' AND date LIKE ?", (jour + "%",))

    for c in captures:
        try:
            prix_lu, bandeau, _ = lire_prix_affiche(c["chemin"], nom)
        except Exception as e:
            log.warning("OCR impossible sur %s : %s", c["chemin"], e)
            prix_lu, bandeau = None, False
        s = statut(c["prix_saisi"], prix_lu)
        ecart = prix_lu - c["prix_saisi"] if prix_lu is not None else None
        ctx.base.execute("INSERT OR REPLACE INTO verifications VALUES (?,?,?,?,?,?,?)",
                         (c["annonce"], c["prix_saisi"], prix_lu, ecart, s, nom, horodatage))
        if s == "suspect":
            ctx.base.execute("INSERT OR REPLACE INTO suspects VALUES (?,?,?,?)",
                             (c["annonce"], "prix", f"prix affiché {prix_lu} FCFA, saisi {c['prix_saisi']} FCFA "
                              f"({'bandeau' if bandeau else 'ligne Prix'})", horodatage))
        bilan[{"conforme": "conformes", "suspect": "suspectes", "illisible": "illisibles"}[s]] += 1
        bilan["bandeaux"] += bandeau

        jeton = lire_jeton_rendu(Path(c["chemin"]), c["annonce"], c["date_capture"])
        if jeton:
            ctx.base.controle(f"/annonce/{c['annonce']}#controle-visuel", jeton, "rendu", jour)
            bilan["jetons_rendu"] += 1
    return bilan


def lire_jeton_rendu(capture: Path, annonce, date_capture):
    """Jeton du canvas « Contrôle visuel ». Image du canvas enregistrée à part si la mission 3 l'a fait,
    sinon la bande du bas de la capture, où le canvas est dessiné (mise en page actuelle)."""
    canvas = capture.with_name(f"controle_{annonce}_{date_capture}.png")
    if canvas.exists():
        return lire_controle_visuel(canvas)
    if not capture.exists():
        return None
    with Image.open(capture) as im:
        l, h = im.size
        bande = capture.with_name(f"_bande_{annonce}.png")
        im.crop((0, int(h * 0.93), int(l * 0.6), h)).save(bande)
    try:
        return lire_controle_visuel(bande)
    finally:
        bande.unlink(missing_ok=True)

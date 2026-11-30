"""Mission 5 / volet IA : préparer l'échantillon de référence que le GROUPE remplit À LA MAIN (responsable : Lux_ou).

Le sujet exige au moins 30 annonces dont le prix affiché a été relevé à la main. Ce script ne relève rien :
il choisit les annonces et prépare le fichier reference.csv avec des colonnes vides à remplir.

Choix de l'échantillon (pour qu'il soit utile, pas seulement aléatoire) :
- toutes les annonces où un bandeau promotionnel est détecté (les cas difficiles pour l'OCR) ;
- toutes les annonces signalées pour photo presque identique ;
- des annonces tirées au hasard (graine fixe, donc reproductible) pour compléter jusqu'à TAILLE.
Les annonces sont réparties entre les 4 membres (colonne releve_par).

Pour chaque ligne, le membre ouvre la fiche (colonne url) comme un acheteur, et note :
- prix_affiche : le prix que l'acheteur voit (celui du bandeau s'il y en a un, sinon le prix de la page) ;
- photo_suspecte : oui si une photo de l'annonce est celle d'une autre annonce, sinon non ;
- date : le jour du relevé ; remarque : si besoin.
Usage :  python -m ia.echantillon   (n'écrase jamais un reference.csv déjà commencé)
"""
import csv
import random
import sys
from pathlib import Path

from PIL import Image

from ia.pretraitements import RACINE, boite_bandeau, zones

TAILLE = 40
GRAINE = 2026
MEMBRES = ["Chef", "Lux_ou", "Dorian", "Daryl"]
COLONNES = ["annonce", "url", "capture", "prix_affiche", "photo_suspecte", "releve_par", "date", "remarque"]


def choisir(base):
    captures = base.lignes("""SELECT c.annonce, c.chemin, a.url FROM captures c
        JOIN annonces a ON a.annonce = c.annonce AND a.collecte_le = (SELECT MAX(collecte_le) FROM annonces WHERE annonce = c.annonce)
        WHERE c.date = (SELECT MAX(date) FROM captures WHERE annonce = c.annonce) ORDER BY c.annonce""")
    avec_bandeau = set()
    for c in captures:
        with Image.open(c["chemin"]) as im:
            if boite_bandeau(zones(im.convert("RGB"))["visuel"]):
                avec_bandeau.add(c["annonce"])
    photo = {l["annonce"] for l in base.lignes("SELECT DISTINCT annonce FROM suspects WHERE motif = 'photo'")}
    choisies = avec_bandeau | photo
    reste = sorted(c["annonce"] for c in captures if c["annonce"] not in choisies)
    random.Random(GRAINE).shuffle(reste)
    choisies |= set(reste[:max(0, TAILLE - len(choisies))])
    return [c for c in captures if c["annonce"] in choisies], len(avec_bandeau), len(photo)


def main():
    from vigie.base import Base
    from vigie.config import Config

    cible = RACINE / "reference.csv"
    if cible.exists() and any(l.get("prix_affiche") for l in csv.DictReader(open(cible, encoding="utf-8"))):
        sys.exit("reference.csv contient déjà des relevés : je ne l'écrase pas.")
    lignes, nb_bandeau, nb_photo = choisir(Base(Config().base_sqlite))
    with open(cible, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLONNES)
        w.writeheader()
        for i, l in enumerate(lignes):
            w.writerow({"annonce": l["annonce"], "url": l["url"], "capture": Path(l["chemin"]).name,
                        "releve_par": MEMBRES[i % len(MEMBRES)]})
    print(f"{len(lignes)} annonces dans {cible.name} ({nb_bandeau} avec bandeau, {nb_photo} photo suspecte, "
          f"le reste tiré au hasard). À remplir À LA MAIN : prix_affiche, photo_suspecte, date.")


if __name__ == "__main__":
    main()

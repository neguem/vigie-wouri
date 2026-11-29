"""Volet ASI : purge (responsable : Chef).

Supprime :
1. les captures de plus de 30 jours (fichier + ligne de la table captures) ;
2. les images des annonces retirées du site : annonces présentes en base mais absentes de la dernière
   collecte (idem pour les partenaires retirés). Le fichier est supprimé, la ligne de photos est conservée
   avec fichier = NULL pour garder l'historique (URL, empreintes, EXIF).

Usage :
    python -m asi.purge               # supprime et affiche ce qui est supprimé
    python -m asi.purge --simulation  # affiche seulement
    python -m asi.purge --jours 30
"""
import argparse
import datetime as dt
from pathlib import Path

from vigie.base import Base
from vigie.config import Config


def taille(chemin):
    try:
        return Path(chemin).stat().st_size
    except OSError:
        return 0


def purger(base: Base, jours=30, simulation=False, aujourdhui=None):
    aujourdhui = aujourdhui or dt.date.today()
    limite = (aujourdhui - dt.timedelta(days=jours)).isoformat()
    bilan = {"captures": 0, "images": 0, "octets": 0, "fichiers": []}

    # 1. captures de plus de `jours` jours (date ISO : comparaison de textes valable)
    for c in base.lignes("SELECT rowid, annonce, chemin, date FROM captures WHERE substr(date, 1, 10) < ?",
                         (limite,)):
        bilan["captures"] += 1
        bilan["octets"] += taille(c["chemin"])
        bilan["fichiers"].append(c["chemin"])
        if not simulation:
            Path(c["chemin"]).unlink(missing_ok=True)
            base.execute("DELETE FROM captures WHERE rowid = ?", (c["rowid"],))

    # 2. images des annonces / partenaires absents de la dernière collecte
    retires = base.lignes("""
        SELECT p.rowid, p.annonce, p.fichier FROM photos p
        WHERE p.fichier IS NOT NULL AND (
          (p.annonce IN (SELECT annonce FROM annonces)
           AND p.annonce NOT IN (SELECT annonce FROM annonces
                                 WHERE collecte_le = (SELECT MAX(collecte_le) FROM annonces)))
          OR
          (p.annonce IN (SELECT partenaire FROM partenaires)
           AND p.annonce NOT IN (SELECT partenaire FROM partenaires
                                 WHERE collecte_le = (SELECT MAX(collecte_le) FROM partenaires))))""")
    for p in retires:
        bilan["images"] += 1
        bilan["octets"] += taille(p["fichier"])
        bilan["fichiers"].append(p["fichier"])
        if not simulation:
            Path(p["fichier"]).unlink(missing_ok=True)
            base.execute("UPDATE photos SET fichier = NULL WHERE rowid = ?", (p["rowid"],))
    return bilan


def main(argv=None):
    ap = argparse.ArgumentParser(prog="asi.purge")
    ap.add_argument("--jours", type=int, default=30)
    ap.add_argument("--simulation", action="store_true")
    args = ap.parse_args(argv)
    cfg = Config().preparer()
    bilan = purger(Base(cfg.base_sqlite), args.jours, args.simulation)
    verbe = "à supprimer" if args.simulation else "supprimés"
    for f in bilan["fichiers"]:
        print(f"{verbe} : {f}")
    print(f"Captures {verbe} : {bilan['captures']} ; images {verbe} : {bilan['images']} ; "
          f"espace libéré : {bilan['octets'] / 1e6:.1f} Mo")


if __name__ == "__main__":
    main()

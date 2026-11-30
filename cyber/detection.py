"""Volet cybersécurité : script de détection (responsable : Dorian).

Exigence : appliqué au journal, il signale le robot et AUCUN visiteur humain.

Piège du journal : un débit élevé ne suffit pas. Un visiteur humain pressé peut dépasser 100 requêtes par
minute, car chaque page qu'il ouvre déclenche aussi le chargement de la feuille de style, du script et des
photos (/static/, /images/). À l'inverse, un robot télécharge directement ce qui l'intéresse.

Règle : une adresse est signalée si elle cumule au moins 3 des 4 indices suivants :
  1. débit maximal > 60 requêtes par minute ;
  2. aucune ressource de page chargée (0 % de /static/) : ce n'est pas un navigateur qui affiche les pages ;
  3. referer vide sur plus de 90 % des requêtes : pas de navigation de page en page ;
  4. au moins une adresse interdite par le robots.txt demandée.
Le robot d'indexation déclaré (bingbot) lit le robots.txt, va lentement et respecte les interdictions :
2 indices au plus, il n'est donc pas signalé.

Usage :  python -m cyber.detection [journal] [--robots chemin]
"""
import argparse
from pathlib import Path

from cyber.journaux import lire_journal
from cyber.robot_14_novembre import DOSSIER, profils, regles_robots

SEUIL_DEBIT = 60
SEUIL_REFERER_VIDE = 0.90
INDICES_MIN = 3


def indices(p):
    return {
        "débit > 60/min": p.debit_max_minute > SEUIL_DEBIT,
        "aucune ressource /static/": p.statiques == 0,
        "referer vide > 90 %": p.part_referer_vide > SEUIL_REFERER_VIDE,
        "adresses interdites demandées": p.interdites > 0,
    }


def detecter(requetes, robots):
    """Renvoie [(profil, indices relevés)] pour chaque adresse signalée."""
    signales = []
    for p in profils(requetes, robots).values():
        releves = [nom for nom, vrai in indices(p).items() if vrai]
        if len(releves) >= INDICES_MIN:
            signales.append((p, releves))
    return sorted(signales, key=lambda x: -x[0].requetes)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cyber.detection")
    ap.add_argument("journal", nargs="?", default=str(DOSSIER / "acces-2026-11-14.log"))
    ap.add_argument("--robots", default=None)
    args = ap.parse_args(argv)
    requetes, _ = lire_journal(args.journal)
    signales = detecter(requetes, regles_robots(args.robots))
    print(f"{len(signales)} adresse(s) signalée(s) sur {len({r.ip for r in requetes})} :")
    for p, releves in signales:
        print(f"  ROBOT {p.ip}  ({p.requetes} requêtes)  UA « {p.user_agent} »  indices : {', '.join(releves)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

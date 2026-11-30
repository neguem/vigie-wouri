"""Volet cybersécurité : robot du 14 novembre (responsable : Dorian).

Usage :
    python -m cyber.journaux                    # télécharge les journaux et le robots.txt (une fois)
    python -m cyber.robot_14_novembre           # analyse donnees/journaux/acces-2026-11-14.log

Pour chaque adresse IP : nombre de requêtes, débit maximal par minute, part des requêtes sur des images,
requêtes et adresses interdites par le robots.txt, part de ressources de page (/static/), part de referer vide.
Le robot de l'incident est l'adresse qui a envoyé le plus de requêtes ; ses chiffres sont ceux demandés
par le sujet (adresse IP, User-Agent, nombre de requêtes, débit maximal par minute, part d'images,
nombre d'adresses interdites demandées).
"""
import argparse
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from urllib.robotparser import RobotFileParser

from cyber.journaux import lire_journal

DOSSIER = Path(__file__).resolve().parent.parent / "donnees" / "journaux"


@dataclass
class Profil:
    ip: str
    requetes: int = 0
    debut: object = None
    fin: object = None
    debit_max_minute: int = 0
    minute_max: str = ""
    images: int = 0
    statiques: int = 0
    referer_vide: int = 0
    robots_txt: int = 0
    interdites: int = 0                       # requêtes vers des adresses interdites
    adresses_interdites: set = field(default_factory=set)
    user_agents: Counter = field(default_factory=Counter)
    statuts: Counter = field(default_factory=Counter)

    @property
    def part_images(self):
        return self.images / self.requetes if self.requetes else 0

    @property
    def part_statiques(self):
        return self.statiques / self.requetes if self.requetes else 0

    @property
    def part_referer_vide(self):
        return self.referer_vide / self.requetes if self.requetes else 0

    @property
    def user_agent(self):
        return self.user_agents.most_common(1)[0][0] if self.user_agents else ""


def regles_robots(chemin_robots=None):
    rp = RobotFileParser()
    chemin = Path(chemin_robots) if chemin_robots else DOSSIER / "robots.txt"
    rp.parse(chemin.read_text(encoding="utf-8").splitlines() if chemin.exists() else [])
    return rp


def profils(requetes, robots: RobotFileParser):
    par_ip = defaultdict(list)
    for r in requetes:
        par_ip[r.ip].append(r)
    resultat = {}
    for ip, liste in par_ip.items():
        liste.sort(key=lambda r: r.date)
        p = Profil(ip, requetes=len(liste), debut=liste[0].date, fin=liste[-1].date)
        minutes = Counter(r.date.strftime("%H:%M") for r in liste)
        p.minute_max, p.debit_max_minute = minutes.most_common(1)[0]
        for r in liste:
            p.user_agents[r.ua] += 1
            p.statuts[r.statut] += 1
            p.images += r.chemin.startswith("/images/")
            p.statiques += r.chemin.startswith("/static/")
            p.referer_vide += r.referer in ("", "-")
            p.robots_txt += r.chemin == "/robots.txt"
            if not robots.can_fetch(r.ua, "http://site" + r.chemin):
                p.interdites += 1
                p.adresses_interdites.add(r.chemin)
        resultat[ip] = p
    return resultat


def robot_de_l_incident(tous):
    return max(tous.values(), key=lambda p: p.requetes)


def tableau_markdown(p: Profil) -> str:
    return "\n".join([
        "| Adresse IP | User-Agent | Requêtes | Débit max / min | Part d'images | Adresses interdites demandées |",
        "|---|---|---|---|---|---|",
        f"| {p.ip} | `{p.user_agent}` | {p.requetes} | {p.debit_max_minute} (à {p.minute_max}) | "
        f"{p.part_images:.0%} ({p.images}) | {len(p.adresses_interdites)} adresses ({p.interdites} requêtes) |",
    ])


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cyber.robot_14_novembre")
    ap.add_argument("journal", nargs="?", default=str(DOSSIER / "acces-2026-11-14.log"))
    ap.add_argument("--robots", default=None, help="robots.txt du site (par défaut donnees/journaux/robots.txt)")
    args = ap.parse_args(argv)
    if not Path(args.journal).exists():
        sys.exit("Journal absent : lancer d'abord  python -m cyber.journaux")

    requetes, illisibles = lire_journal(args.journal)
    tous = profils(requetes, regles_robots(args.robots))
    p = robot_de_l_incident(tous)
    print(f"{len(requetes)} requêtes lues ({illisibles} lignes illisibles), {len(tous)} adresses IP\n")
    print(tableau_markdown(p))
    print(f"\nPériode : {p.debut:%H:%M:%S} -> {p.fin:%H:%M:%S} ; statuts : {dict(p.statuts)}")
    print(f"Ressources de page (/static/) : {p.part_statiques:.0%} ; referer vide : {p.part_referer_vide:.0%} ; "
          f"robots.txt lu : {p.robots_txt} fois")
    print("\nLes 5 adresses suivantes (comparaison) :")
    for q in sorted(tous.values(), key=lambda q: -q.requetes)[1:6]:
        print(f"  {q.ip:16} {q.requetes:5} req, max {q.debit_max_minute:3}/min, images {q.part_images:.0%}, "
              f"/static/ {q.part_statiques:.0%}, referer vide {q.part_referer_vide:.0%}, interdites {q.interdites}")


if __name__ == "__main__":
    main()

"""Volet cybersécurité : lecture des journaux d'accès (responsable : Dorian).

Les journaux sont téléchargés PAR HTTP depuis l'espace partenaire (page /espace/journaux/), jamais lus
dans le dossier du site :
    /espace/journaux/acces-2026-11-14.log   journée de l'incident
    /espace/journaux/mes-acces.log          accès de notre groupe

Format « combined » d'Apache/nginx, une requête par ligne :
    IP - - [14/Nov/2026:14:03:19 +0100] "GET /chemin HTTP/1.1" 200 6195 "referer" "user-agent"
"""
import asyncio
import datetime as dt
import re
from dataclasses import dataclass

RE_LIGNE = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<date>[^\]]+)\] "(?P<methode>\S+) (?P<chemin>\S+)[^"]*" '
    r'(?P<statut>\d{3}) (?P<octets>\S+) "(?P<referer>[^"]*)" "(?P<ua>[^"]*)"')

JOURNAUX = {"incident": "acces-2026-11-14.log", "groupe": "mes-acces.log"}


@dataclass
class Requete:
    ip: str
    date: dt.datetime
    methode: str
    chemin: str
    statut: int
    octets: int
    referer: str
    ua: str


def lire_ligne(ligne: str):
    m = RE_LIGNE.match(ligne)
    if not m:
        return None
    g = m.groupdict()
    return Requete(g["ip"], dt.datetime.strptime(g["date"], "%d/%b/%Y:%H:%M:%S %z"), g["methode"], g["chemin"],
                   int(g["statut"]), int(g["octets"]) if g["octets"].isdigit() else 0, g["referer"], g["ua"])


def lire_journal(chemin):
    """Renvoie (requêtes, nombre de lignes illisibles)."""
    requetes, illisibles = [], 0
    with open(chemin, encoding="utf-8", errors="replace") as f:
        for ligne in f:
            r = lire_ligne(ligne.rstrip("\n"))
            if r:
                requetes.append(r)
            elif ligne.strip():
                illisibles += 1
    return requetes, illisibles


async def telecharger_journaux(ctx):
    """Télécharge les deux journaux dans donnees/journaux/ (connexion à l'espace partenaire)."""
    from vigie.espace_partenaire import se_connecter

    dossier = ctx.cfg.dossier_donnees / "journaux"
    dossier.mkdir(parents=True, exist_ok=True)
    chemins = {}
    async with ctx.collecteur() as c:
        await se_connecter(c, ctx.cfg)
        r = await c.get("wouri", f"{ctx.cfg.url_wouri}/robots.txt")     # utile à l'analyse des adresses interdites
        (dossier / "robots.txt").write_text(r.text, encoding="utf-8")
        for nom, fichier in JOURNAUX.items():
            r = await c.get("wouri", f"{ctx.cfg.url_wouri}/espace/journaux/{fichier}")
            r.raise_for_status()
            (dossier / fichier).write_bytes(r.content)
            chemins[nom] = dossier / fichier
    return chemins


def main():
    from vigie.__main__ import Contexte
    from vigie.base import Base
    from vigie.config import Config

    cfg = Config().preparer()
    ctx = Contexte(cfg, Base(cfg.base_sqlite), "journaux")
    for nom, chemin in asyncio.run(telecharger_journaux(ctx)).items():
        print(f"{nom} : {chemin}")


if __name__ == "__main__":
    main()

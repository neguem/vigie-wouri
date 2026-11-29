"""Mission 2 : collecte des annonces avec Scrapy (responsable : Chef).

Lance le projet Scrapy du dossier scrapy_vigie/ dans un processus séparé (le réacteur Twisted de Scrapy
ne peut démarrer qu'une fois par processus), puis renvoie le bilan du jour lu dans la base.
Le spider passe par le module commun de la mission 1 (scrapy_vigie/vigie_scrapy/middlewares.py).
"""
import subprocess
import sys

from .base import aujourdhui
from .config import RACINE


def executer(ctx) -> dict:
    journal = ctx.cfg.dossier_logs / "scrapy.log"
    r = subprocess.run(
        [sys.executable, "-m", "scrapy", "crawl", "marketplace", "-s", f"LOG_FILE={journal}"],
        cwd=RACINE / "scrapy_vigie")
    if r.returncode != 0:
        raise RuntimeError(f"Scrapy a échoué (code {r.returncode}), voir {journal}")

    jour = aujourdhui()
    compter = lambda sql, *p: ctx.base.lignes(sql, p)[0]["n"]  # noqa: E731
    return {
        "annonces": compter("SELECT COUNT(*) n FROM annonces WHERE collecte_le=?", jour),
        "partenaires": compter("SELECT COUNT(*) n FROM partenaires WHERE collecte_le=?", jour),
        "photos": compter("SELECT COUNT(*) n FROM photos WHERE decouverte_par LIKE 'scrapy%'"),
        "jetons": compter("SELECT COUNT(*) n FROM controles WHERE jour=? AND source='html'", jour),
        "rejets": compter("SELECT COUNT(*) n FROM rejets WHERE date LIKE ?", jour + "%"),
    }

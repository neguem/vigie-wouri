"""Mission 6 : la Vigie se lance par une seule commande.

    python -m vigie              # exécution complète
    python -m vigie --reset      # repartir d'une base vide (soutenance)
    python -m vigie --seulement captures ocr

Chaque étape est un module de vigie/ qui expose `executer(ctx)` (fonction normale ou `async`)
et renvoie un petit dictionnaire de bilan. Une étape en échec est journalisée (table etapes, logs/)
et n'interrompt pas les suivantes. Durées et statuts servent au volet ASI.
Code de sortie 1 si la collecte (étape annonces) échoue : le timer systemd déclenche alors l'alerte.
"""
import argparse
import asyncio
import importlib
import inspect
import json
import logging
import shutil
import time
import uuid
from dataclasses import dataclass

from .base import Base, maintenant
from .collecte import Collecteur
from .config import Config

# (module, responsable, description) : l'ordre compte
ETAPES = [
    ("annonces",          "Chef",   "M2 : collecte Scrapy (annonces, partenaires, photos, jetons)"),
    ("captures",          "Dorian", "M3 : captures Playwright des fiches"),
    ("espace_partenaire", "Dorian", "M3 : connexion + API interne du tableau de bord"),
    ("telechargement",    "Dorian (reprise)", "M4 : téléchargement asynchrone des photos (ETag, SHA-256, pHash, EXIF)"),
    ("commons",           "Dorian (reprise)", "M4 : images Wikimedia Commons + mentions de crédit"),
    ("ocr",               "Lux_ou", "M5 : lecture du prix sur les captures (Tesseract)"),
    ("similarite",        "Lux_ou", "M5 : photos presque identiques (empreinte perceptuelle)"),
    ("rapport",           "Chef",   "M6 : rapport HTML/Markdown de l'exécution"),
]


@dataclass
class Contexte:
    cfg: Config
    base: Base
    execution: str

    def collecteur(self):
        """À utiliser dans `async with ctx.collecteur() as c:` : toutes les requêtes passent par la mission 1."""
        return Collecteur.depuis_config(self.cfg, base=self.base)


def lancer(module, ctx):
    resultat = module.executer(ctx)
    if inspect.iscoroutine(resultat):
        resultat = asyncio.run(resultat)
    return resultat


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vigie")
    ap.add_argument("--reset", action="store_true", help="supprimer base, images et captures avant de commencer")
    ap.add_argument("--seulement", nargs="*", help="n'exécuter que ces étapes")
    args = ap.parse_args(argv)

    cfg = Config()
    if args.reset:
        cfg.base_sqlite.unlink(missing_ok=True)
        for d in (cfg.dossier_images, cfg.dossier_captures):
            shutil.rmtree(d, ignore_errors=True)
    cfg.preparer()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s",
        handlers=[logging.FileHandler(cfg.dossier_logs / "vigie.log", encoding="utf-8")])
    ctx = Contexte(cfg, Base(cfg.base_sqlite), time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4])

    echec_collecte = False
    for nom, qui, description in ETAPES:
        if args.seulement and nom not in args.seulement:
            continue
        print(f"→ {description} ({qui})", flush=True)
        debut, t0 = maintenant(), time.perf_counter()
        bilan, erreur = None, None
        try:
            bilan = lancer(importlib.import_module(f".{nom}", __package__), ctx)
            statut = "ok"
        except NotImplementedError:
            statut = "a_faire"
        except Exception as e:  # une étape en échec n'interrompt pas les suivantes
            statut, erreur = "erreur", f"{type(e).__name__}: {e}"
            logging.exception("étape %s", nom)
            echec_collecte |= nom == "annonces"
        duree = round(time.perf_counter() - t0, 2)
        ctx.base.execute("INSERT INTO etapes VALUES (?,?,?,?,?,?,?)",
                         (ctx.execution, nom, debut, duree, statut,
                          json.dumps(bilan, ensure_ascii=False, default=str), erreur))
        print(f"  {statut.upper()} en {duree} s {bilan or erreur or ''}", flush=True)

    return 1 if echec_collecte else 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Pipelines de la mission 2 : validation Pydantic (rejets journalisés), puis enregistrement SQLite.

Une seconde exécution le même jour ne crée pas de doublons : clés primaires + INSERT OR REPLACE / IGNORE.
"""
import json
import logging

from pydantic import ValidationError
from scrapy.exceptions import DropItem

from vigie.base import Base, maintenant
from vigie.config import Config
from vigie.modeles import Annonce, Photo

log = logging.getLogger(__name__)


class ValidationPipeline:
    def open_spider(self, spider=None):
        self.base = Base(Config().preparer().base_sqlite)
        self.rejets = 0

    def process_item(self, item, spider=None):
        modele = {"annonce": Annonce, "photo": Photo}.get(item.get("_type"))
        if modele is None:
            return item
        champs = {k: v for k, v in item.items() if k in modele.model_fields}
        try:
            valide = modele(**champs)
        except ValidationError as e:
            self.rejets += 1
            erreurs = "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())
            self.base.execute("INSERT INTO rejets VALUES (?,?,?,?)",
                              (item.get("url"), erreurs, json.dumps(item, ensure_ascii=False, default=str),
                               maintenant()))
            log.warning("rejet %s : %s", item.get("url") or item.get("annonce"), erreurs)
            raise DropItem(erreurs)
        return {**item, **valide.model_dump()}

    def close_spider(self, spider=None):
        log.info("rejets Pydantic : %s", self.rejets)


class SQLitePipeline:
    def open_spider(self, spider=None):
        self.base = Base(Config().preparer().base_sqlite)

    def process_item(self, item, spider=None):
        t = item["_type"]
        if t == "annonce":
            self.base.execute(
                "INSERT OR REPLACE INTO annonces VALUES (?,?,?,?,?,?,?,?,?,?)",
                (item["annonce"], item["titre"], item["isbn"], item["partenaire"], item["prix"],
                 item["etat"], item["description"], item["url"], item.get("jsonld"), item["collecte_le"]))
        elif t == "partenaire":
            self.base.execute(
                "INSERT OR REPLACE INTO partenaires VALUES (?,?,?,?,?)",
                (item["partenaire"], item["nom"], item["ville"], item["url"], item["collecte_le"]))
        elif t == "photo":
            # n'écrase pas les colonnes remplies plus tard par le téléchargeur (mission 4)
            self.base.execute(
                "INSERT INTO photos (annonce, url, largeur, decouverte_par) VALUES (?,?,?,?) "
                "ON CONFLICT(annonce, url) DO UPDATE SET largeur = COALESCE(excluded.largeur, photos.largeur)",
                (item["annonce"], item["url"], item.get("largeur"),
                 "scrapy-partenaire" if item.get("origine") == "partenaire" else "scrapy"))
        elif t == "controle":
            self.base.controle(item["chemin"], item["jeton"], item["source"])
        return item

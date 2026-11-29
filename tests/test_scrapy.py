"""Mission 2 : le spider et les pipelines testés SANS le site, sur des pages enregistrées (tests/fixtures)."""
import sys
from pathlib import Path

import pytest
from scrapy.exceptions import DropItem
from scrapy.http import HtmlResponse, Request

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "scrapy_vigie"))

from vigie_scrapy.spiders.marketplace import MarketplaceSpider  # noqa: E402

FIX = RACINE / "tests" / "fixtures"
BASE = "http://127.0.0.1:8000"


def reponse(fichier, chemin):
    url = BASE + chemin
    return HtmlResponse(url=url, body=(FIX / fichier).read_bytes(), encoding="utf-8", request=Request(url))


def par_type(sortie, t):
    return [x for x in sortie if isinstance(x, dict) and x.get("_type") == t]


def test_liste_suit_fiches_et_pagination():
    sortie = list(MarketplaceSpider().parse_liste(reponse("liste_page1.html", "/annonces/")))
    requetes = [x for x in sortie if isinstance(x, Request)]
    assert sum("/annonce/" in r.url for r in requetes) == 12
    assert any(r.url.endswith("/annonces/?page=2") for r in requetes)
    assert par_type(sortie, "controle")[0]["source"] == "html"


def test_derniere_page_sans_suivante():
    sortie = list(MarketplaceSpider().parse_liste(reponse("liste_derniere_page.html", "/annonces/?page=13")))
    assert not any("page=" in r.url for r in sortie if isinstance(r, Request))
    assert par_type(sortie, "controle")[0]["chemin"] == "/annonces/?page=13"


def test_fiche_annonce_champs_et_toutes_les_tailles():
    sortie = list(MarketplaceSpider().parse_annonce(reponse("annonce_a0001.html", "/annonce/la-pirogue-de-foumban-a0001")))
    a = par_type(sortie, "annonce")[0]
    assert (a["annonce"], a["isbn"], a["prix"], a["etat"]) == ("A0001", "9782916843353", 15000, "usé")
    assert a["partenaire"] == "La Case aux Livres"
    largeurs = sorted({p["largeur"] for p in par_type(sortie, "photo")})
    assert largeurs == [400, 800, 1200]
    assert any("/partenaire/" in r.url for r in sortie if isinstance(r, Request))


def test_page_partenaire():
    sortie = list(MarketplaceSpider().parse_partenaire(reponse("partenaire_p06.html", "/partenaire/la-case-aux-livres")))
    p = par_type(sortie, "partenaire")[0]
    assert (p["partenaire"], p["nom"], p["ville"]) == ("P06", "La Case aux Livres", "Bafoussam")
    assert len(par_type(sortie, "photo")) == 6        # 2 photos x 3 tailles


def test_pipelines_rejet_et_sans_doublon(tmp_path, monkeypatch):
    from vigie import config
    monkeypatch.setattr(config.Config, "base_sqlite", property(lambda self: tmp_path / "v.db"))
    monkeypatch.setattr(config.Config, "preparer", lambda self: self)
    from vigie_scrapy.pipelines import SQLitePipeline, ValidationPipeline

    v, s = ValidationPipeline(), SQLitePipeline()
    v.open_spider(), s.open_spider()
    bonne = {"_type": "annonce", "annonce": "A1", "titre": "T", "isbn": "9782916843353", "partenaire": "P",
             "prix": 1000, "etat": "Neuf", "description": None, "url": "/a/1", "jsonld": None,
             "collecte_le": "2026-11-29"}
    for _ in range(2):                                   # seconde exécution le même jour
        s.process_item(v.process_item(dict(bonne)))
    assert s.base.lignes("SELECT COUNT(*) n FROM annonces")[0]["n"] == 1

    with pytest.raises(DropItem):
        v.process_item({**bonne, "isbn": "123"})
    assert s.base.lignes("SELECT COUNT(*) n FROM rejets")[0]["n"] == 1

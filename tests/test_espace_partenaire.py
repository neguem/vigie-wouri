"""Mission 3 (espace partenaire) testée SANS le site : faux serveur (MockTransport) qui exige le jeton csrf,
le cookie de session et l'en-tête X-Requested-With."""
import asyncio
import json

import httpx2
import pytest

from vigie import espace_partenaire
from vigie.__main__ import Contexte
from vigie.base import Base
from vigie.collecte import Collecteur, Source
from vigie.config import Config

SITE = "http://wouri.test"


def contexte(tmp_path, transport=None):
    cfg = Config()
    cfg.url_wouri, cfg.mot_de_passe, cfg.identifiant = SITE, "secret-test", "G99"
    cfg.dossier_captures = tmp_path / "captures"
    cfg.dossier_captures.mkdir()
    ctx = Contexte(cfg, Base(tmp_path / "v.db"), "T")
    src = Source("wouri", "VigieWouri/1.0 (+G99; test@exemple.cm)", 2, 0.0, True)
    ctx.collecteur = lambda: Collecteur([src], base=ctx.base, transport=transport)
    return ctx


# ----------------------------------------------------------------------------- espace partenaire
def faux_espace(request):
    if request.url.path == "/robots.txt":
        return httpx2.Response(200, text="User-agent: *\nDisallow: /recherche\n")
    if request.url.path == "/espace/connexion" and request.method == "GET":
        return httpx2.Response(200, text='<form><input type="hidden" name="csrf" value="abc123"></form>')
    if request.url.path == "/espace/connexion" and request.method == "POST":
        corps = request.content.decode()
        if "csrf=abc123" in corps and "mot_de_passe=secret-test" in corps and "identifiant=G99" in corps:
            return httpx2.Response(302, headers={"Location": "/espace/", "Set-Cookie": "session_vigie=ok; Path=/"})
        return httpx2.Response(302, headers={"Location": "/espace/connexion"})
    if request.url.path == "/espace/":
        return httpx2.Response(200, text="tableau de bord")
    if request.url.path == "/espace/api/statistiques":
        if "session_vigie=ok" not in request.headers.get("cookie", ""):
            return httpx2.Response(401, json={"erreur": "non connecté"})
        if request.headers.get("X-Requested-With") != "fetch":
            return httpx2.Response(400, json={"erreur": "requête invalide"})
        return httpx2.Response(200, json={"genere_le": "2026-11-29T10:00:00", "controle": "jeton-api",
                                          "annonces": [{"annonce": "A0001", "vues": 10, "clics": 2,
                                                        "ajouts_panier": 1, "ventes": 1}]})
    return httpx2.Response(404)


def test_espace_partenaire_connexion_puis_api_rejouee(tmp_path):
    ctx = contexte(tmp_path, httpx2.MockTransport(faux_espace))
    bilan = asyncio.run(espace_partenaire.executer(ctx))
    assert bilan["annonces_stats"] == 1
    stats = {l["cle"]: l["valeur"] for l in ctx.base.lignes("SELECT cle, valeur FROM stats_partenaire")}
    assert json.loads(stats["A0001"])["ventes"] == 1
    assert ctx.base.lignes("SELECT source, jeton FROM controles")[0] == {"source": "api", "jeton": "jeton-api"}


def test_espace_partenaire_mauvais_mot_de_passe(tmp_path):
    ctx = contexte(tmp_path, httpx2.MockTransport(faux_espace))
    ctx.cfg.mot_de_passe = "faux"
    with pytest.raises(RuntimeError, match="connexion refusée"):
        asyncio.run(espace_partenaire.executer(ctx))


def test_lire_csrf():
    assert espace_partenaire.lire_csrf('<input type="hidden" name="csrf" value="x9">') == "x9"


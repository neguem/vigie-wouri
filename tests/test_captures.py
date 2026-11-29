import asyncio
import hashlib
from types import SimpleNamespace

import httpx2

from vigie.base import Base
from vigie.captures import (
    _enregistrer_photos,
    executer,
    _origine,
    _photos_depuis_attributs,
    _router_requete,
)
from vigie.collecte import AccesInterdit, Collecteur, Source


def test_photos_depuis_src_et_srcset():
    images = [{
        "src": "/images/livre-800.jpg",
        "srcset": "/images/livre-400.jpg 400w, /images/livre-800.jpg 800w, /images/livre-1200.jpg 1200w",
    }]

    assert _photos_depuis_attributs(images, "http://wouri.test/annonce/a1") == [
        ("http://wouri.test/images/livre-400.jpg", 400),
        ("http://wouri.test/images/livre-800.jpg", 800),
        ("http://wouri.test/images/livre-1200.jpg", 1200),
    ]


def test_enregistrer_photos_preserve_les_donnees_de_telechargement(tmp_path):
    base = Base(tmp_path / "vigie.db")
    base.execute(
        "INSERT INTO photos (annonce, url, fichier, sha256, decouverte_par) VALUES (?, ?, ?, ?, ?)",
        ("A1", "http://wouri.test/livre-400.jpg", "livre.jpg", "empreinte", "scrapy"),
    )

    _enregistrer_photos(base, "A1", [
        ("http://wouri.test/livre-400.jpg", 400),
        ("http://wouri.test/livre-800.jpg", 800),
    ])

    photos = base.lignes("SELECT * FROM photos ORDER BY url")
    assert len(photos) == 2
    assert (photos[0]["fichier"], photos[0]["sha256"], photos[0]["decouverte_par"]) == (
        "livre.jpg", "empreinte", "scrapy"
    )
    assert photos[1]["decouverte_par"] == "playwright"


class FausseRoute:
    def __init__(self, url, method="GET", headers=None):
        self.request = SimpleNamespace(url=url, method=method, headers=headers or {})
        self.aborted = False
        self.fulfilled = None

    async def abort(self):
        self.aborted = True

    async def fulfill(self, **kwargs):
        self.fulfilled = kwargs


class FauxCollecteur:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    async def get(self, source, url, headers=None):
        self.calls.append((source, url, headers))
        if self.error:
            raise self.error
        return self.response


def test_router_requete_passe_par_collecteur_et_applique_robots():
    response = SimpleNamespace(
        status_code=200,
        headers={"content-type": "text/html", "content-length": "4"},
        content=b"page",
    )
    collecteur = FauxCollecteur(response=response)
    route = FausseRoute(
        "http://wouri.test/annonce/a1",
        headers={"accept": "text/html", "user-agent": "navigateur"},
    )

    asyncio.run(_router_requete(route, collecteur, _origine("http://wouri.test"), set()))

    assert collecteur.calls == [("wouri", "http://wouri.test/annonce/a1", {"accept": "text/html"})]
    assert route.fulfilled["body"] == b"page"
    assert "content-length" not in route.fulfilled["headers"]


def test_router_bloque_url_externe_et_url_interdite():
    collecteur = FauxCollecteur(error=AccesInterdit("interdit"))
    externe = FausseRoute("https://example.org/image.png")
    interdite = FausseRoute("http://wouri.test/prive")
    urls_interdites = set()

    async def scenario():
        await _router_requete(externe, collecteur, _origine("http://wouri.test"), urls_interdites)
        await _router_requete(interdite, collecteur, _origine("http://wouri.test"), urls_interdites)

    asyncio.run(scenario())

    assert externe.aborted
    assert interdite.aborted
    assert collecteur.calls == [("wouri", "http://wouri.test/prive", {})]
    assert urls_interdites == {"http://wouri.test/prive"}


def test_executer_capture_le_bloc_et_enregistre_le_jeton(tmp_path):
    base = Base(tmp_path / "vigie.db")
    url = "http://wouri.test/annonce/a1"
    base.execute(
        "INSERT INTO annonces (annonce, url, collecte_le) VALUES (?, ?, ?)",
        ("A1", url, "2026-11-29"),
    )
    requetes = []
    html = (
        '<article class="annonce" data-id="A1"><h1>Annonce test</h1>'
        '<div class="galerie-suite" data-nb="0"></div>'
        '<canvas class="controle-visuel" data-v="jeton-visuel"></canvas></article>'
    )

    def transport(request):
        requetes.append(request)
        if request.url.path == "/robots.txt":
            return httpx2.Response(404)
        if request.url.path == "/annonce/a1":
            return httpx2.Response(200, text=html, headers={"content-type": "text/html"})
        return httpx2.Response(404)

    cfg = SimpleNamespace(
        url_wouri="http://wouri.test",
        ua_wouri="VigieWouri/1.0 (+G11; test@example.org)",
        dossier_captures=tmp_path / "captures",
        simultanees_wouri=1,
        delai_wouri=0,
        ua_commons="VigieWouri test",
        simultanees_commons=3,
        delai_commons=0,
    )
    ctx = SimpleNamespace(
        cfg=cfg,
        base=base,
        collecteur=lambda: Collecteur(
            [Source("wouri", cfg.ua_wouri, max_simultanees=1, delai_min=0)],
            base=base,
            transport=httpx2.MockTransport(transport),
        ),
    )

    bilan = asyncio.run(executer(ctx))

    assert bilan == {"annonces": 1, "captures": 1, "photos": 0, "jetons": 1, "refusees": 0}
    capture = base.lignes("SELECT * FROM captures WHERE annonce = 'A1'")[0]
    capture_path = tmp_path / "captures" / f"A1_{capture['date']}.png"
    assert capture_path.is_file()
    assert capture["sha256"] == hashlib.sha256(capture_path.read_bytes()).hexdigest()
    assert capture["url"] == url and capture["navigateur"].startswith("Chromium ")
    assert base.lignes("SELECT * FROM controles WHERE source = 'playwright'")[0]["jeton"] == "jeton-visuel"
    assert [request.url.path for request in requetes] == ["/robots.txt", "/annonce/a1"]
    assert all(request.headers["user-agent"] == cfg.ua_wouri for request in requetes)

import asyncio
from fractions import Fraction
from types import SimpleNamespace
import httpx2
from PIL import Image

from vigie.base import Base
from vigie.collecte import Collecteur, Source
from vigie.commons import executer as executer_commons
from vigie.telechargement import executer as executer_telechargement


def _jpeg(exif=None):
    from io import BytesIO

    fichier = BytesIO()
    Image.new("RGB", (40, 30), (80, 120, 160)).save(fichier, "JPEG", exif=exif)
    return fichier.getvalue()


def _png(size=(40, 30)):
    from io import BytesIO

    fichier = BytesIO()
    Image.new("RGB", size, (80, 120, 160)).save(fichier, "PNG")
    return fichier.getvalue()


def _collecteur(transport):
    return Collecteur(
        [
            Source("wouri", "VigieWouri test", 1, 0, True),
            Source("commons", "VigieWouri test", 3, 0, False),
        ],
        transport=transport,
    )


def test_telechargement_photo_hash_exif_gps_jeton_et_reprise_304(tmp_path):
    exif = Image.Exif()
    exif[271] = "Appareil de test"
    exif[306] = "2026:11:30 18:00:00"
    exif[270] = "wouri-controle:preuve-123"
    exif[34853] = {
        1: "N",
        2: (Fraction(4), Fraction(3), Fraction(0)),
        3: "W",
        4: (Fraction(9), Fraction(46), Fraction(4)),
    }
    contenu = _jpeg(exif)
    appels_image = []

    def transport(request):
        if request.url.path == "/robots.txt":
            return httpx2.Response(404)
        appels_image.append(request)
        if request.headers.get("If-None-Match") == '"v1"':
            return httpx2.Response(304, headers={"ETag": '"v1"'})
        return httpx2.Response(
            200,
            content=contenu,
            headers={
                "Content-Type": "image/jpeg",
                "Content-Length": str(len(contenu)),
                "ETag": '"v1"',
            },
        )

    base = Base(tmp_path / "vigie.db")
    base.execute(
        "INSERT INTO photos (annonce, url) VALUES (?, ?)",
        ("A1", "http://wouri.test/images/a1.jpg"),
    )
    cfg = SimpleNamespace(
        url_wouri="http://wouri.test",
        dossier_images=tmp_path / "images",
    )
    ctx = SimpleNamespace(
        cfg=cfg,
        base=base,
        collecteur=lambda: _collecteur(httpx2.MockTransport(transport)),
    )

    premier = asyncio.run(executer_telechargement(ctx))
    photo = base.lignes("SELECT * FROM photos WHERE annonce = 'A1'")[0]
    assert premier["telechargees"] == 1
    assert photo["fichier"] and photo["sha256"] and photo["phash"]
    assert photo["type"] == "image/jpeg"
    assert photo["exif_appareil"] == "Appareil de test"
    assert photo["exif_date"] == "2026:11:30 18:00:00"
    assert photo["gps_lat"] == 4.05
    assert round(photo["gps_lon"], 5) == -9.76778
    assert base.lignes("SELECT jeton FROM controles WHERE source = 'exif'") == [
        {"jeton": "preuve-123"}
    ]

    second = asyncio.run(executer_telechargement(ctx))
    assert second["inchangees_304"] == 1
    assert appels_image[-1].headers["If-None-Match"] == '"v1"'


def test_telechargement_refuse_un_contenu_non_image_sans_creer_fichier(tmp_path):
    def transport(request):
        if request.url.path == "/robots.txt":
            return httpx2.Response(404)
        return httpx2.Response(
            200,
            content=b"<html>not an image</html>",
            headers={"Content-Type": "text/html", "Content-Length": "25"},
        )

    base = Base(tmp_path / "vigie.db")
    base.execute(
        "INSERT INTO photos (annonce, url) VALUES (?, ?)",
        ("A1", "http://wouri.test/images/a1.jpg"),
    )
    ctx = SimpleNamespace(
        cfg=SimpleNamespace(url_wouri="http://wouri.test", dossier_images=tmp_path / "images"),
        base=base,
        collecteur=lambda: _collecteur(httpx2.MockTransport(transport)),
    )

    bilan = asyncio.run(executer_telechargement(ctx))

    assert bilan["refusees"] == 1
    assert base.lignes("SELECT fichier FROM photos")[0]["fichier"] is None
    assert not (tmp_path / "images").exists()


def test_commons_pagine_et_ne_garde_que_les_licences_autorisees(tmp_path):
    image = _png((960, 600))
    requetes_api = []
    fiches = {
        "CC BY 4.0": {
            "title": "File:Douala 1.png",
            "thumburl": "https://thumb.wikimedia.org/wikipedia/commons/douala1.png",
            "license": "CC BY 4.0",
        },
        "CC BY-SA 4.0": {
            "title": "File:Douala 2.png",
            "thumburl": "https://thumb.wikimedia.org/wikipedia/commons/douala2.png",
            "license": "CC BY-SA 4.0",
        },
        "CC BY-NC 4.0": {
            "title": "File:Douala NC.png",
            "thumburl": "https://thumb.wikimedia.org/wikipedia/commons/nc.png",
            "license": "CC BY-NC 4.0",
        },
    }

    def api_page(fiche):
        return {
            "title": fiche["title"],
            "imageinfo": [{
                "thumburl": fiche["thumburl"],
                "thumbwidth": 960,
                "width": 1600,
                "sha1": "abc123",
                "descriptionurl": "https://commons.wikimedia.org/wiki/" + fiche["title"].replace(" ", "_"),
                "extmetadata": {
                    "LicenseShortName": {"value": fiche["license"]},
                    "Artist": {"value": "<a href='https://commons.test/a'>Auteur test</a>"},
                },
            }],
        }

    def transport(request):
        if request.url.host == "commons.wikimedia.org":
            requetes_api.append(request)
            query = dict(request.url.params)
            category = query["gcmtitle"]
            if category != "Category:Douala":
                return httpx2.Response(200, json={"query": {"pages": []}})
            if query.get("gcmcontinue"):
                return httpx2.Response(200, json={"query": {"pages": [api_page(fiches["CC BY-SA 4.0"])]}})
            return httpx2.Response(
                200,
                json={
                    "query": {"pages": [
                        api_page(fiches["CC BY 4.0"]),
                        api_page(fiches["CC BY-NC 4.0"]),
                    ]},
                    "continue": {"continue": "||", "gcmcontinue": "page|2"},
                },
            )
        if request.headers.get("If-None-Match") == '"img1"':
            return httpx2.Response(304, headers={"ETag": '"img1"'})
        return httpx2.Response(
            200,
            content=image,
            headers={"Content-Type": "image/png", "Content-Length": str(len(image)), "ETag": '"img1"'},
        )

    base = Base(tmp_path / "vigie.db")
    cfg = SimpleNamespace(
        url_commons="https://commons.wikimedia.org/w/api.php",
        simultanees_commons=3,
        dossier_images=tmp_path / "images",
    )
    ctx = SimpleNamespace(
        cfg=cfg,
        base=base,
        collecteur=lambda: _collecteur(httpx2.MockTransport(transport)),
    )

    bilan = asyncio.run(executer_commons(ctx))
    rows = base.lignes("SELECT * FROM commons ORDER BY titre")

    assert bilan["images_retenues"] == 2
    assert len(rows) == 2
    assert all(row["largeur"] == 800 and row["fichier"] for row in rows)
    assert all("Auteur test" in row["credit"] for row in rows)
    assert {row["licence"] for row in rows} == {"CC BY 4.0", "CC BY-SA 4.0"}
    douala_pages = [
        dict(request.url.params)
        for request in requetes_api
        if dict(request.url.params).get("gcmtitle") == "Category:Douala"
    ]
    assert len(douala_pages) == 2
    assert douala_pages[1]["gcmcontinue"] == "page|2"

    second = asyncio.run(executer_commons(ctx))
    assert second["miniatures_inchangees_304"] == 2
    assert second["images_retenues"] == 2

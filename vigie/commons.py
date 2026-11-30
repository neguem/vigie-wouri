"""Mission 4 : recherche et téléchargement d'images libres Wikimedia Commons."""
import asyncio
import hashlib
import html
import logging
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

from .base import aujourdhui
from .collecte import AccesInterdit
from .telechargement import RefusTelechargement, telecharger_image

log = logging.getLogger("vigie.commons")

VILLES = (
    ("Douala", "Category:Douala"),
    ("Yaoundé", "Category:Yaoundé"),
    ("Bafoussam", "Category:Bafoussam"),
)
HOTES_MINIATURES = {"thumb.wikimedia.org", "upload.wikimedia.org"}
MAX_SIMULTANEES = 3


def _texte_extmetadata(extmetadata, cle, defaut=""):
    valeur = extmetadata.get(cle, {})
    if isinstance(valeur, dict):
        valeur = valeur.get("value", defaut)
    if not isinstance(valeur, str):
        return defaut
    sans_html = re.sub(r"<[^>]*>", "", valeur)
    return html.unescape(sans_html).strip()


def licence_autorisee(licence: str) -> bool:
    normalisee = re.sub(r"\s+", " ", licence.strip()).upper()
    if normalisee in {"CC0", "CC0 1.0", "PDM"}:
        return True
    if normalisee.startswith("CC0 ") or normalisee.startswith("PUBLIC DOMAIN"):
        return True
    return bool(re.fullmatch(r"CC BY(?:-SA)? \d+(?:\.\d+)?", normalisee))


def _extraire_image(page: dict):
    informations = page.get("imageinfo") or []
    if not informations:
        return None
    info = informations[0]
    ext = info.get("extmetadata") or {}
    licence = _texte_extmetadata(ext, "LicenseShortName")
    if not licence_autorisee(licence):
        return None
    miniature = info.get("thumburl")
    if not miniature:
        return None
    auteur = (
        _texte_extmetadata(ext, "Attribution")
        or _texte_extmetadata(ext, "Artist", "Auteur inconnu")
    )
    page_description = info.get("descriptionurl") or (
        "https://commons.wikimedia.org/wiki/" + page.get("title", "").replace(" ", "_")
    )
    credit = f"Photo : {auteur} — {licence} — {page_description}"
    return {
        "titre": page.get("title", ""),
        "url_miniature": miniature,
        "largeur": info.get("thumbwidth") or min(int(info.get("width") or 800), 800),
        "sha1": info.get("sha1"),
        "licence": licence,
        "auteur": auteur,
        "page": page_description,
        "credit": credit,
    }


def _nom_fichier(ville: str, titre: str, url: str) -> str:
    cle = hashlib.sha256(titre.encode("utf-8")).hexdigest()[:16]
    extension = Path(urlsplit(url).path).suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".tif", ".tiff"}:
        extension = ".img"
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", ville).strip("_") or "ville"
    return f"commons_{slug}_{cle}{extension}"


def _miniature_autorisee(url: str) -> bool:
    parsed = urlsplit(url)
    return (
        parsed.scheme == "https"
        and parsed.hostname is not None
        and parsed.hostname.lower() in HOTES_MINIATURES
        and parsed.username is None
    )


async def _pages_categorie(collecteur, endpoint: str, categorie: str):
    params = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "generator": "categorymembers",
        "gcmtitle": categorie,
        "gcmtype": "file",
        "gcmlimit": "50",
        "prop": "imageinfo",
        "iiprop": "url|size|sha1|extmetadata",
        "iiurlwidth": "800",
    }
    while True:
        reponse = await collecteur.get("commons", endpoint, params=params)
        if reponse.status_code != 200:
            raise RuntimeError(
                f"API Commons a répondu HTTP {reponse.status_code} pour {categorie}"
            )
        donnees = reponse.json()
        if "error" in donnees:
            erreur = donnees["error"]
            raise RuntimeError(
                f"Erreur API Commons pour {categorie}: {erreur.get('code')} "
                f"{erreur.get('info', '')}"
            )
        pages = donnees.get("query", {}).get("pages", [])
        if isinstance(pages, dict):
            pages = list(pages.values())
        yield pages
        continuation = donnees.get("continue")
        if not continuation:
            break
        params.update(continuation)


async def executer(ctx) -> dict:
    endpoint = ctx.cfg.url_commons
    endpoint_url = urlsplit(endpoint)
    if endpoint_url.scheme != "https" or endpoint_url.hostname != "commons.wikimedia.org":
        raise ValueError("L'API Commons doit utiliser https://commons.wikimedia.org.")

    max_simultanees = max(1, min(MAX_SIMULTANEES, ctx.cfg.simultanees_commons))
    semaphore = asyncio.Semaphore(max_simultanees)
    telechargees = refusees = inchangees = conservees = 0
    erreurs = []
    titres_vus = set()

    async with ctx.collecteur() as collecteur:
        for ville, categorie in VILLES:
            async for pages in _pages_categorie(collecteur, endpoint, categorie):
                candidats = []
                for page in pages:
                    image = _extraire_image(page)
                    if image is None or not image["titre"] or image["titre"] in titres_vus:
                        continue
                    if not _miniature_autorisee(image["url_miniature"]):
                        refusees += 1
                        log.warning("miniature Commons refusée : %s", image["url_miniature"])
                        continue
                    titres_vus.add(image["titre"])
                    candidats.append(image)

                async def traiter(image):
                    nonlocal telechargees, refusees, inchangees, conservees
                    async with semaphore:
                        existante = ctx.base.lignes(
                            "SELECT fichier, etag, largeur FROM commons WHERE titre = ?",
                            (image["titre"],),
                        )
                        ancienne = existante[0] if existante else {}
                        chemin = Path(ancienne["fichier"]) if ancienne.get("fichier") else None
                        cible = chemin if chemin and chemin.is_file() else (
                            ctx.cfg.dossier_images / "commons" /
                            _nom_fichier(ville, image["titre"], image["url_miniature"])
                        )
                        try:
                            resultat = await telecharger_image(
                                collecteur,
                                "commons",
                                image["url_miniature"],
                                cible,
                                etag=ancienne.get("etag"),
                                largeur_max=800,
                            )
                        except (RefusTelechargement, AccesInterdit) as exc:
                            refusees += 1
                            erreurs.append({"titre": image["titre"], "erreur": str(exc)})
                            log.warning("miniature refusée %s : %s", image["titre"], exc)
                            return

                        if resultat["inchangee"]:
                            inchangees += 1
                            conservees += 1
                            ctx.base.execute(
                                """UPDATE commons
                                   SET ville = ?, page = ?, url_miniature = ?, largeur = ?, sha1 = ?,
                                       licence = ?, auteur = ?, credit = ?, collecte_le = ?
                                   WHERE titre = ?""",
                                (
                                    ville, image["page"], image["url_miniature"],
                                    ancienne.get("largeur"), image["sha1"], image["licence"],
                                    image["auteur"], image["credit"],
                                    time.strftime("%Y-%m-%dT%H:%M:%S"), image["titre"],
                                ),
                            )
                            return

                        ctx.base.execute(
                            """INSERT INTO commons
                               (titre, ville, page, url_miniature, largeur, sha1, licence,
                                auteur, credit, fichier, sha256, phash, etag, collecte_le)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                               ON CONFLICT(titre) DO UPDATE SET
                                 ville = excluded.ville, page = excluded.page,
                                 url_miniature = excluded.url_miniature, largeur = excluded.largeur,
                                 sha1 = excluded.sha1, licence = excluded.licence,
                                 auteur = excluded.auteur, credit = excluded.credit,
                                 fichier = excluded.fichier, sha256 = excluded.sha256,
                                 phash = excluded.phash, etag = excluded.etag,
                                 collecte_le = excluded.collecte_le""",
                            (
                                image["titre"], ville, image["page"], image["url_miniature"],
                                resultat["largeur"], image["sha1"], image["licence"],
                                image["auteur"], image["credit"], str(cible.resolve()),
                                resultat["sha256"], resultat["phash"], resultat["etag"],
                                time.strftime("%Y-%m-%dT%H:%M:%S"),
                            ),
                        )
                        telechargees += 1
                        conservees += 1

                await asyncio.gather(*(traiter(image) for image in candidats))

    return {
        "miniatures_telechargees": telechargees,
        "miniatures_inchangees_304": inchangees,
        "images_retenues": conservees,
        "refusees": refusees,
        "erreurs": erreurs,
    }

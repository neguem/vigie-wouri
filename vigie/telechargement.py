"""Mission 4 : téléchargement contrôlé des photos Wouri."""
import hashlib
import logging
import os
import re
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

import imagehash
from PIL import Image, ImageOps

from .base import aujourdhui
from .collecte import AccesInterdit

log = logging.getLogger("vigie.telechargement")

TAILLE_MAX_IMAGE = 20 * 1024 * 1024
TAILLES_BLOC = 64 * 1024
EXTENSIONS_IMAGE = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
TAGS_TEXTE_EXIF = {270, 37510, 40092, 40093, 40094, 40095}
JETON_CONTROLE = re.compile(r"(?:wouri[-_ ]?)?controle\s*[:=]\s*([^\s,;]+)", re.IGNORECASE)


class RefusTelechargement(ValueError):
    """Image refusée : réponse HTTP ou contenu non conforme."""


def _origine(url: str):
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username is not None:
        raise RefusTelechargement(f"URL d'image invalide : {url}")
    try:
        return parsed.scheme.lower(), parsed.hostname.lower(), parsed.port
    except ValueError as exc:
        raise RefusTelechargement(f"Port d'URL invalide : {url}") from exc


def _texte(valeur):
    if isinstance(valeur, bytes):
        return valeur.decode("utf-8", errors="replace").strip("\x00 ")
    if isinstance(valeur, str):
        return valeur.strip("\x00 ")
    return ""


def _rational(valeur):
    try:
        return float(valeur)
    except (TypeError, ValueError, ZeroDivisionError, OverflowError):
        return None


def _coordonnees_gps(valeurs, reference):
    if not valeurs or reference not in ("N", "S", "E", "W"):
        return None
    dms = [_rational(v) for v in valeurs]
    if any(v is None for v in dms) or len(dms) != 3:
        return None
    coordonnee = dms[0] + dms[1] / 60 + dms[2] / 3600
    return -coordonnee if reference in ("S", "W") else coordonnee


def analyser_image(chemin: Path, largeur_max=None) -> dict:
    """Valide l'image et extrait empreintes, EXIF et éventuels jetons de contrôle."""
    chemin = Path(chemin)
    try:
        with Image.open(chemin) as image:
            image.verify()
        with Image.open(chemin) as image:
            if largeur_max is not None and image.width > largeur_max:
                raise RefusTelechargement(
                    f"miniature trop large ({image.width} px, maximum {largeur_max})"
                )
            exif = image.getexif()
            appareil = _texte(exif.get(271)) or _texte(exif.get(272)) or None
            date_exif = (
                _texte(exif.get(36867))
                or _texte(exif.get(36868))
                or _texte(exif.get(306))
                or None
            )
            gps = exif.get_ifd(34853) if 34853 in exif else {}
            latitude = _coordonnees_gps(gps.get(2), gps.get(1))
            longitude = _coordonnees_gps(gps.get(4), gps.get(3))

            textes = []
            for tag, valeur in exif.items():
                if tag in TAGS_TEXTE_EXIF:
                    texte = _texte(valeur)
                    if texte:
                        textes.append(texte)
            for cle, valeur in image.info.items():
                if "xmp" in str(cle).lower() or "comment" in str(cle).lower():
                    texte = _texte(valeur)
                    if texte:
                        textes.append(texte)
            jetons = sorted({match.group(1) for texte in textes
                             for match in JETON_CONTROLE.finditer(texte)})

            orientee = ImageOps.exif_transpose(image).convert("RGB")
            perceptuelle = str(imagehash.phash(orientee))
            return {
                "format": image.format,
                "largeur": image.width,
                "hauteur": image.height,
                "exif_appareil": appareil,
                "exif_date": date_exif,
                "gps_lat": latitude,
                "gps_lon": longitude,
                "phash": perceptuelle,
                "jetons": jetons,
            }
    except RefusTelechargement:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise RefusTelechargement(f"fichier image illisible : {exc}") from exc


def _redimensionner(chemin: Path, largeur_max: int) -> bool:
    with Image.open(chemin) as image:
        if image.width <= largeur_max:
            return False
        format_image = image.format or "JPEG"
        image.load()
        image = ImageOps.exif_transpose(image)
        image.thumbnail((largeur_max, image.height), Image.Resampling.LANCZOS)
        transparence = "A" in image.getbands() or "transparency" in image.info
        if format_image == "JPEG":
            pixels = image.convert("RGB")
            options = {"quality": 90, "optimize": True}
        elif format_image == "GIF":
            pixels = image.convert("P", palette=Image.Palette.ADAPTIVE)
            options = {}
        elif format_image in ("PNG", "WEBP", "TIFF", "BMP"):
            pixels = image.convert("RGBA" if transparence else "RGB")
            options = {"optimize": True} if format_image == "PNG" else {}
        else:
            raise RefusTelechargement(f"format non pris en charge pour redimensionner : {format_image}")

        copie = Image.new(pixels.mode, pixels.size)
        copie.paste(pixels)
        with tempfile.NamedTemporaryFile(
            dir=chemin.parent,
            prefix=f".{chemin.stem}.resize.",
            suffix=".part",
            delete=False,
        ) as fichier:
            temporaire = Path(fichier.name)
        try:
            copie.save(temporaire, format=format_image, **options)
            os.replace(temporaire, chemin)
        finally:
            if temporaire.exists():
                temporaire.unlink()
    return True


async def telecharger_image(
    collecteur,
    source: str,
    url: str,
    destination: Path,
    etag=None,
    largeur_max=None,
) -> dict:
    """Télécharge par blocs, vérifie le contenu et remplace atomiquement le fichier."""
    destination = Path(destination)
    entetes = {"If-None-Match": etag} if etag and destination.is_file() else {}
    temporaire = None

    async with collecteur.flux(source, url, entetes) as reponse:
        if reponse.status_code == 304:
            if not destination.is_file():
                raise RefusTelechargement("réponse 304 mais copie locale absente")
            return {"inchangee": True}
        if reponse.status_code < 200 or reponse.status_code >= 300:
            raise RefusTelechargement(f"réponse HTTP {reponse.status_code}")

        type_contenu = reponse.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if not type_contenu.startswith("image/") or type_contenu == "image/svg+xml":
            raise RefusTelechargement(f"Content-Type refusé : {type_contenu or 'absent'}")
        try:
            taille_annoncee = int(reponse.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise RefusTelechargement("Content-Length invalide") from exc
        if taille_annoncee < 0 or taille_annoncee > TAILLE_MAX_IMAGE:
            raise RefusTelechargement(f"taille annoncée invalide : {taille_annoncee}")
        if taille_annoncee == 0:
            raise RefusTelechargement("Content-Length absent ou nul")

        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            with tempfile.NamedTemporaryFile(
                dir=destination.parent,
                prefix=f".{destination.stem}.",
                suffix=".part",
                delete=False,
            ) as fichier:
                temporaire = Path(fichier.name)
                empreinte = hashlib.sha256()
                taille = 0
                async for bloc in reponse.aiter_bytes(chunk_size=TAILLES_BLOC):
                    taille += len(bloc)
                    if taille > TAILLE_MAX_IMAGE:
                        raise RefusTelechargement(
                            f"image supérieure à la limite de {TAILLE_MAX_IMAGE} octets"
                        )
                    fichier.write(bloc)
                    empreinte.update(bloc)
                if taille != taille_annoncee:
                    raise RefusTelechargement(
                        f"taille reçue ({taille}) différente de Content-Length ({taille_annoncee})"
                    )

            redimensionnee = largeur_max is not None and _redimensionner(temporaire, largeur_max)
            metadonnees = analyser_image(temporaire, largeur_max=largeur_max)
            if redimensionnee:
                taille = temporaire.stat().st_size
                empreinte = hashlib.sha256()
                with temporaire.open("rb") as fichier:
                    for bloc in iter(lambda: fichier.read(TAILLES_BLOC), b""):
                        empreinte.update(bloc)
            os.replace(temporaire, destination)
            temporaire = None
        finally:
            if temporaire is not None and temporaire.exists():
                temporaire.unlink()

    return {
        "inchangee": False,
        "type": type_contenu,
        "octets": taille,
        "sha256": empreinte.hexdigest(),
        "etag": reponse.headers.get("ETag"),
        **metadonnees,
    }


def _nom_fichier(annonce: str, url: str) -> str:
    identifiant = re.sub(r"[^A-Za-z0-9._-]+", "_", annonce).strip("._-") or "annonce"
    extension = Path(urlsplit(url).path).suffix.lower()
    if extension not in EXTENSIONS_IMAGE:
        extension = ".img"
    cle_url = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    return f"{identifiant}_{cle_url}{extension}"


def _origine_site(url: str):
    parsed = urlsplit(url)
    return parsed.scheme.lower(), parsed.hostname.lower(), parsed.port


async def executer(ctx) -> dict:
    base_url = ctx.cfg.url_wouri
    origine_autorisee = _origine_site(base_url)
    photos = ctx.base.lignes(
        "SELECT annonce, url, etag, fichier FROM photos WHERE url IS NOT NULL ORDER BY annonce, url"
    )
    telechargees = inchangees = refusees = gps = 0
    erreurs = []

    async with ctx.collecteur() as collecteur:
        for photo in photos:
            url = photo["url"]
            try:
                if _origine(url) != origine_autorisee:
                    raise RefusTelechargement("hôte de l'image différent du site Wouri configuré")
                destination = ctx.cfg.dossier_images / "wouri" / _nom_fichier(photo["annonce"], url)
                chemin_local = Path(photo["fichier"]) if photo["fichier"] else destination
                if not chemin_local.is_file():
                    chemin_local = destination
                resultat = await telecharger_image(
                    collecteur, "wouri", url, chemin_local, etag=photo["etag"]
                )
            except (RefusTelechargement, AccesInterdit) as exc:
                refusees += 1
                erreurs.append({"url": url, "erreur": str(exc)})
                log.warning("photo refusée %s : %s", url, exc)
                continue

            if resultat["inchangee"]:
                inchangees += 1
                ctx.base.execute(
                    "UPDATE photos SET telecharge_le = ? WHERE annonce = ? AND url = ?",
                    (time.strftime("%Y-%m-%dT%H:%M:%S"), photo["annonce"], url),
                )
                continue

            fichier = str(chemin_local.resolve())
            ctx.base.execute(
                """UPDATE photos
                   SET fichier = ?, type = ?, octets = ?, etag = ?, sha256 = ?, phash = ?,
                       exif_appareil = ?, exif_date = ?, gps_lat = ?, gps_lon = ?, telecharge_le = ?
                   WHERE annonce = ? AND url = ?""",
                (
                    fichier, resultat["type"], resultat["octets"], resultat["etag"],
                    resultat["sha256"], resultat["phash"], resultat["exif_appareil"],
                    resultat["exif_date"], resultat["gps_lat"], resultat["gps_lon"],
                    time.strftime("%Y-%m-%dT%H:%M:%S"), photo["annonce"], url,
                ),
            )
            for jeton in resultat["jetons"]:
                ctx.base.controle(fichier, jeton, "exif", jour=aujourdhui())
            telechargees += 1
            gps += resultat["gps_lat"] is not None and resultat["gps_lon"] is not None

    return {
        "photos": len(photos),
        "telechargees": telechargees,
        "inchangees_304": inchangees,
        "refusees": refusees,
        "avec_gps": gps,
        "erreurs": erreurs,
    }

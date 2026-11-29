"""Mission 3 : rendu dynamique et captures d'écran (Playwright)."""
import hashlib
import logging
import re
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright

from .base import aujourdhui
from .collecte import AccesInterdit

log = logging.getLogger(__name__)

VIEWPORT = {"width": 1280, "height": 900}
_HEADERS_DE_TRANSPORT = {
    "connection", "content-encoding", "content-length", "host", "keep-alive",
    "proxy-authenticate", "proxy-authorization", "te", "trailers",
    "transfer-encoding", "upgrade", "user-agent",
}


def _origine(url):
    p = urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        return None
    port = p.port or (443 if p.scheme == "https" else 80)
    return p.scheme.lower(), p.hostname.lower(), port


def _photos_depuis_attributs(images, base_url):
    """Construit les URL absolues des images et leurs largeurs depuis src/srcset."""
    photos = {}
    for image in images:
        srcset = image.get("srcset") or ""
        for candidat in srcset.split(","):
            parties = candidat.strip().split()
            if not parties:
                continue
            largeur = None
            if len(parties) > 1:
                match = re.fullmatch(r"(\d+)w", parties[1])
                if match:
                    largeur = int(match.group(1))
            url = urljoin(base_url, parties[0])
            if url not in photos or photos[url] is None:
                photos[url] = largeur

        src = image.get("src")
        if src:
            url = urljoin(base_url, src)
            match = re.search(r"-(\d+)\.[a-zA-Z0-9]+$", urlsplit(url).path)
            largeur = int(match.group(1)) if match else None
            if url not in photos or photos[url] is None:
                photos[url] = largeur
    return list(photos.items())


def _enregistrer_photos(base, annonce, photos):
    for url, largeur in photos:
        base.execute(
            """INSERT INTO photos (annonce, url, largeur, decouverte_par)
               VALUES (?, ?, ?, 'playwright')
               ON CONFLICT(annonce, url) DO UPDATE SET
                 largeur = COALESCE(excluded.largeur, photos.largeur),
                 decouverte_par = CASE
                   WHEN photos.decouverte_par IS NULL OR photos.decouverte_par = ''
                   THEN 'playwright' ELSE photos.decouverte_par END""",
            (annonce, url, largeur),
        )


async def _router_requete(route, collecteur, origine, interdites):
    requete = route.request
    if requete.method != "GET" or _origine(requete.url) != origine:
        await route.abort()
        return

    entetes = {
        nom: valeur for nom, valeur in requete.headers.items()
        if nom.lower() not in _HEADERS_DE_TRANSPORT
    }
    try:
        reponse = await collecteur.get("wouri", requete.url, headers=entetes)
    except AccesInterdit:
        interdites.add(requete.url)
        await route.abort()
        return

    entetes = {
        nom: valeur for nom, valeur in reponse.headers.items()
        if nom.lower() not in _HEADERS_DE_TRANSPORT
    }
    await route.fulfill(status=reponse.status_code, headers=entetes, body=reponse.content)


async def _charger_galerie(page, article):
    precedente = -1
    stable = 0
    for _ in range(60):
        etat = await article.evaluate(
            """article => {
                const galerie = article.querySelector('.galerie-suite');
                const images = [...article.querySelectorAll('img')];
                return {
                    nbGalerie: galerie ? galerie.querySelectorAll('img').length : 0,
                    attendu: galerie ? Number(galerie.dataset.nb || 0) : 0,
                    chargees: images.filter(img => img.complete && img.naturalWidth > 0).length,
                    total: images.length
                };
            }"""
        )
        complet = (
            etat["nbGalerie"] >= etat["attendu"]
            and etat["chargees"] == etat["total"]
        )
        if complet and etat["nbGalerie"] == precedente:
            stable += 1
            if stable >= 2:
                return
        else:
            stable = 0
        precedente = etat["nbGalerie"]

        galerie = article.locator(".galerie-suite")
        if await galerie.count():
            await galerie.scroll_into_view_if_needed()
        await page.evaluate("window.scrollBy(0, window.innerHeight)")
        await page.wait_for_timeout(250)

    raise RuntimeError("La galerie n'a pas fini de charger toutes ses photos.")


def _chemin_capture(dossier, annonce, jour):
    identifiant = re.sub(r"[^A-Za-z0-9._-]+", "_", str(annonce)).strip("._-")
    if not identifiant:
        raise ValueError("Identifiant d'annonce invalide pour nommer la capture.")
    return Path(dossier) / f"{identifiant}_{jour}.png"


async def executer(ctx) -> dict:
    origine = _origine(ctx.cfg.url_wouri)
    if origine is None:
        raise ValueError(f"URL Wouri invalide : {ctx.cfg.url_wouri!r}")

    annonces = ctx.base.lignes(
        """SELECT a.annonce, a.url FROM annonces AS a
           WHERE a.collecte_le = (
             SELECT MAX(a2.collecte_le) FROM annonces AS a2 WHERE a2.annonce = a.annonce
           )
           ORDER BY a.annonce"""
    )
    if not annonces:
        return {"annonces": 0, "captures": 0, "photos": 0, "jetons": 0, "refusees": 0}

    ctx.cfg.dossier_captures.mkdir(parents=True, exist_ok=True)
    jour = aujourdhui()
    captures = photos_total = jetons_total = refusees = 0

    async with ctx.collecteur() as collecteur:
        async with async_playwright() as playwright:
            navigateur = await playwright.chromium.launch()
            try:
                contexte = await navigateur.new_context(
                    user_agent=ctx.cfg.ua_wouri,
                    viewport=VIEWPORT,
                    device_scale_factor=1,
                )
                interdites = set()
                await contexte.route(
                    "**/*",
                    lambda route: _router_requete(route, collecteur, origine, interdites),
                )
                page = await contexte.new_page()

                for annonce in annonces:
                    identifiant = annonce["annonce"]
                    url = urljoin(ctx.cfg.url_wouri.rstrip("/") + "/", annonce["url"])
                    if not identifiant or _origine(url) != origine:
                        raise ValueError(f"URL ou identifiant d'annonce invalide : {url!r}")

                    try:
                        reponse = await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
                    except PlaywrightError:
                        if url in interdites:
                            refusees += 1
                            log.warning("robots.txt interdit la fiche %s", url)
                            continue
                        raise
                    if reponse is None or reponse.status >= 400:
                        statut = "aucune réponse" if reponse is None else str(reponse.status)
                        raise RuntimeError(f"Chargement de {url} impossible ({statut}).")

                    article = page.locator("article.annonce")
                    await article.wait_for(state="visible")
                    await _charger_galerie(page, article)

                    attributs = await article.locator("img").evaluate_all(
                        """images => images.map(img => ({
                            src: img.getAttribute('src'),
                            srcset: img.getAttribute('srcset')
                        }))"""
                    )
                    images = [
                        (photo_url, largeur)
                        for photo_url, largeur in _photos_depuis_attributs(attributs, url)
                        if _origine(photo_url) == origine
                    ]
                    _enregistrer_photos(ctx.base, identifiant, images)
                    photos_total += len(images)

                    jetons = await article.locator("canvas.controle-visuel[data-v]").evaluate_all(
                        "elements => elements.map(element => element.getAttribute('data-v')).filter(Boolean)"
                    )
                    chemin_url = urlsplit(url).path or "/"
                    for index, jeton in enumerate(jetons):
                        chemin = chemin_url if index == 0 else f"{chemin_url}#controle-{index + 1}"
                        ctx.base.controle(chemin, jeton, "playwright", jour=jour)
                    jetons_total += len(jetons)

                    chemin_capture = _chemin_capture(ctx.cfg.dossier_captures, identifiant, jour)
                    capture = await article.screenshot(
                        path=str(chemin_capture),
                        animations="disabled",
                    )
                    empreinte = hashlib.sha256(capture).hexdigest()
                    navigateur_nom = f"Chromium {navigateur.version}"
                    ctx.base.execute(
                        """INSERT INTO captures (annonce, chemin, sha256, date, url, navigateur)
                           VALUES (?, ?, ?, ?, ?, ?)
                           ON CONFLICT(annonce, date) DO UPDATE SET
                             chemin = excluded.chemin, sha256 = excluded.sha256,
                             url = excluded.url, navigateur = excluded.navigateur""",
                        (identifiant, str(chemin_capture), empreinte, jour, url, navigateur_nom),
                    )
                    captures += 1
            finally:
                await navigateur.close()

    return {
        "annonces": len(annonces),
        "captures": captures,
        "photos": photos_total,
        "jetons": jetons_total,
        "refusees": refusees,
    }

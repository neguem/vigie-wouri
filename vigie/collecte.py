"""Mission 1 : module de collecte responsable, commun à tous les composants de la Vigie.

Toute requête vers le site Wouri ou vers Wikimedia Commons passe par ici :
- User-Agent propre à chaque source (format imposé pour Wouri, politique Wikimedia pour Commons) ;
- robots.txt lu AVANT la première requête : une adresse interdite n'est jamais demandée,
  le Crawl-delay est appliqué ;
- nombre de requêtes simultanées borné par source (3 au plus pour Commons) ;
- 429 / 503 : attente de Retry-After, ou d'au moins 5 s (puis de plus en plus) en son absence ;
  cette attente retarde aussi les requêtes suivantes vers la même source ;
- chaque requête est enregistrée dans la table requetes(source, url, statut, octets, duree_ms, date).

Deux usages :
- asynchrone (missions 3, 4) : `async with Collecteur(...) as c: r = await c.get("wouri", url)`
  ou, pour écrire par blocs : `async with c.flux("wouri", url) as r: async for bloc in r.aiter_bytes(): ...`
- Scrapy (mission 2) : un middleware réutilise `Politique` (robots, délai, Retry-After, journal).
"""
import asyncio
import contextlib
import email.utils
import logging
import time
from dataclasses import dataclass, field
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx2

log = logging.getLogger("vigie.collecte")

ATTENTE_MIN_SANS_RETRY_AFTER = 5.0   # exigence du sujet : au moins 5 s après un 429 / 503 sans Retry-After
STATUTS_A_REPRENDRE = (429, 503)


class AccesInterdit(Exception):
    """L'adresse est interdite par le robots.txt : la requête n'est pas envoyée."""


def lire_retry_after(valeur, essai=0):
    """Durée d'attente en secondes : Retry-After (secondes ou date HTTP), sinon au moins 5 s, croissante."""
    if valeur:
        valeur = valeur.strip()
        if valeur.replace(".", "", 1).isdigit():
            return float(valeur)
        try:
            date = email.utils.parsedate_to_datetime(valeur)
            return max(0.0, date.timestamp() - time.time())
        except (TypeError, ValueError):
            pass
    return ATTENTE_MIN_SANS_RETRY_AFTER * (2 ** essai)


@dataclass
class Source:
    nom: str                      # "wouri" | "commons"
    user_agent: str
    max_simultanees: int = 2
    delai_min: float = 0.5        # secondes entre deux requêtes vers cette source
    respecter_robots: bool = True  # False pour l'API Commons : régie par la politique API Wikimedia


@dataclass
class Politique:
    """État de politesse d'une source, indépendant du client HTTP (réutilisable par Scrapy)."""
    source: Source
    horloge: callable = time.monotonic
    robots: RobotFileParser | None = None
    crawl_delay: float = 0.0
    prochaine: float = 0.0        # instant (horloge) avant lequel aucune requête ne doit partir

    @property
    def delai(self):
        return max(self.source.delai_min, self.crawl_delay)

    def charger_robots(self, texte, statut):
        rp = RobotFileParser()
        # robots.txt absent (404) : tout est permis ; inaccessible (401/403) : tout est interdit
        if statut in (401, 403):
            rp.disallow_all = True
        else:
            rp.parse(texte.splitlines() if statut == 200 else [])
        self.robots = rp
        self.crawl_delay = float(rp.crawl_delay(self.source.user_agent) or 0)

    def autorise(self, url):
        if not self.source.respecter_robots or self.robots is None:
            return True
        return self.robots.can_fetch(self.source.user_agent, url)

    def attente_avant_envoi(self):
        """Secondes à attendre avant d'envoyer, et réserve le créneau suivant."""
        maintenant = self.horloge()
        depart = max(maintenant, self.prochaine)
        self.prochaine = depart + self.delai
        return depart - maintenant

    def bloquer(self, secondes):
        """Après un 429 / 503 : plus aucune requête vers cette source avant `secondes`."""
        self.prochaine = max(self.prochaine, self.horloge() + secondes)


class Collecteur:
    def __init__(self, sources, base=None, transport=None, sommeil=asyncio.sleep,
                 horloge=time.monotonic, max_reprises=4, timeout=30.0):
        self.sources = {s.nom: s for s in sources}
        self.politiques = {s.nom: Politique(s, horloge=horloge) for s in sources}
        self.semaphores = {s.nom: asyncio.Semaphore(s.max_simultanees) for s in sources}
        self.verrous = {s.nom: asyncio.Lock() for s in sources}
        self.verrous_robots = {s.nom: asyncio.Lock() for s in sources}
        self.base = base
        self.sommeil = sommeil
        self.horloge = horloge
        self.max_reprises = max_reprises
        self._transport = transport
        self._timeout = timeout
        self.client = None

    @classmethod
    def depuis_config(cls, cfg, base=None, **kw):
        return cls([
            Source("wouri", cfg.ua_wouri, cfg.simultanees_wouri, cfg.delai_wouri, True),
            Source("commons", cfg.ua_commons, cfg.simultanees_commons, cfg.delai_commons, False),
        ], base=base, **kw)

    async def __aenter__(self):
        self.client = httpx2.AsyncClient(transport=self._transport, timeout=self._timeout,
                                         follow_redirects=True)
        return self

    async def __aexit__(self, *exc):
        await self.client.aclose()

    # ------------------------------------------------------------------ journal
    def _journaliser(self, source, url, statut, octets, debut):
        duree_ms = int((time.perf_counter() - debut) * 1000)
        if self.base is not None:
            self.base.requete(source, url, statut, octets, duree_ms)
        log.info("%s %s %s %s o %s ms", source, statut, url, octets, duree_ms)

    # ------------------------------------------------------------------ robots.txt
    async def _verifier_robots(self, source, url):
        pol = self.politiques[source]
        if not pol.source.respecter_robots:
            return
        async with self.verrous_robots[source]:
            if pol.robots is None:      # première requête vers cette source : lire le robots.txt d'abord
                p = urlparse(url)
                r = await self._envoyer_brut(source, "GET", f"{p.scheme}://{p.netloc}/robots.txt", {})
                pol.charger_robots(r.text, r.status_code)
        if not pol.autorise(url):
            log.warning("robots.txt interdit %s : requête non envoyée", url)
            raise AccesInterdit(url)

    # ------------------------------------------------------------------ envoi
    async def _attendre_creneau(self, source):
        async with self.verrous[source]:
            attente = self.politiques[source].attente_avant_envoi()
        if attente > 0:
            await self.sommeil(attente)

    async def _envoyer_brut(self, source, methode, url, headers, stream=False, **kw):
        """Une requête, avec reprises sur 429/503 et erreurs réseau. Le sémaphore borne la concurrence."""
        pol = self.politiques[source]
        entetes = {"User-Agent": pol.source.user_agent, **(headers or {})}
        for essai in range(self.max_reprises + 1):
            await self._attendre_creneau(source)
            debut = time.perf_counter()
            try:
                async with self.semaphores[source]:
                    req = self.client.build_request(methode, url, headers=entetes, **kw)
                    r = await self.client.send(req, stream=stream)
            except httpx2.TransportError as e:
                self._journaliser(source, url, 0, 0, debut)
                if essai == self.max_reprises:
                    raise
                attente = 2 ** essai
                log.warning("erreur réseau %s (%s), reprise dans %s s", url, e, attente)
                pol.bloquer(attente)
                continue
            octets = int(r.headers.get("Content-Length", 0)) if stream else len(r.content)
            self._journaliser(source, url, r.status_code, octets, debut)
            if r.status_code in STATUTS_A_REPRENDRE and essai < self.max_reprises:
                attente = lire_retry_after(r.headers.get("Retry-After"), essai)
                log.warning("%s sur %s : attente %.1f s", r.status_code, url, attente)
                pol.bloquer(attente)
                if stream:
                    await r.aclose()
                continue
            return r
        return r

    # ------------------------------------------------------------------ pour un navigateur piloté (mission 3)
    async def verifier(self, source, url):
        """Lève AccesInterdit si le robots.txt interdit l'adresse (le robots.txt est lu au premier appel)."""
        await self._verifier_robots(source, url)

    def autorise(self, source, url):
        """Version synchrone, une fois le robots.txt lu (pour filtrer les requêtes du navigateur)."""
        return self.politiques[source].autorise(url)

    async def patienter(self, source):
        """Attend le créneau suivant (délai, Crawl-delay, Retry-After) avant une navigation."""
        await self._attendre_creneau(source)

    def bloquer(self, source, valeur_retry_after, essai=0):
        """Après un 429 / 503 reçu par le navigateur : retarde toutes les requêtes suivantes."""
        attente = lire_retry_after(valeur_retry_after, essai)
        self.politiques[source].bloquer(attente)
        return attente

    def journaliser(self, source, url, statut, octets, duree_ms):
        """Enregistre une requête faite par le navigateur dans la table requetes."""
        if self.base is not None:
            self.base.requete(source, url, statut, octets, int(duree_ms))

    async def get(self, source, url, headers=None, **kw):
        """kw : params=... (paramètres d'URL), comme httpx2."""
        await self._verifier_robots(source, url)
        return await self._envoyer_brut(source, "GET", url, headers, **kw)

    async def post(self, source, url, headers=None, **kw):
        """kw : data=... (formulaire) ou json=..., comme httpx2. Les cookies sont conservés."""
        await self._verifier_robots(source, url)
        return await self._envoyer_brut(source, "POST", url, headers, **kw)

    @contextlib.asynccontextmanager
    async def flux(self, source, url, headers=None):
        """Réponse en flux, pour écrire un fichier par blocs (mission 4)."""
        await self._verifier_robots(source, url)
        r = await self._envoyer_brut(source, "GET", url, headers, stream=True)
        try:
            yield r
        finally:
            await r.aclose()

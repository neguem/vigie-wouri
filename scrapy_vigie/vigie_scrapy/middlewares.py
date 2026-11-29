"""Branche le module commun de la mission 1 sur Scrapy.

- Au démarrage : lecture du robots.txt AVANT toute autre requête (via httpx2, requête journalisée),
  puis délai de téléchargement = max(délai configuré, Crawl-delay).
- Avant chaque requête : une adresse interdite par le robots.txt est abandonnée sans être envoyée.
- Après chaque réponse : enregistrement dans la table requetes ; sur 429 / 503, attente de Retry-After
  (au moins 5 s sans l'en-tête, croissante ensuite) qui retarde aussi les requêtes suivantes, puis reprise.
"""
import logging
import time
from urllib.parse import urlparse

import httpx2
from scrapy import signals
from scrapy.exceptions import IgnoreRequest

from vigie.base import Base
from vigie.collecte import STATUTS_A_REPRENDRE, Politique, Source, lire_retry_after
from vigie.config import Config

log = logging.getLogger(__name__)
MAX_REPRISES = 4


class PolitesseMiddleware:
    def __init__(self, crawler):
        self.crawler = crawler
        self.cfg = Config().preparer()
        self.base = Base(self.cfg.base_sqlite)
        source = Source("wouri", self.cfg.ua_wouri, self.cfg.simultanees_wouri, self.cfg.delai_wouri, True)
        self.politique = Politique(source)
        crawler.signals.connect(self.spider_opened, signal=signals.spider_opened)

    @classmethod
    def from_crawler(cls, crawler):
        return cls(crawler)

    # ------------------------------------------------------------- robots.txt d'abord
    def spider_opened(self, spider):
        url = self.cfg.url_wouri + "/robots.txt"
        debut = time.perf_counter()
        r = httpx2.get(url, headers={"User-Agent": self.cfg.ua_wouri}, timeout=30)
        self.base.requete("wouri", url, r.status_code, len(r.content), int((time.perf_counter() - debut) * 1000))
        self.politique.charger_robots(r.text, r.status_code)
        # le délai d'un créneau Scrapy est fixé à sa création (première requête vers l'hôte) :
        # on impose ici, avant toute requête, délai = max(délai configuré, Crawl-delay)
        hote = urlparse(self.cfg.url_wouri).hostname   # clé de créneau Scrapy : nom d hôte sans port
        downloader = self.crawler.engine.downloader
        downloader.per_slot_settings.setdefault(hote, {})["delay"] = self.politique.delai
        for creneau in downloader.slots.values():
            creneau.delay = max(creneau.delay, self.politique.delai)
        log.info("robots.txt lu : Crawl-delay %s s, délai appliqué %s s",
                 self.politique.crawl_delay, self.politique.delai)

    def process_request(self, request, spider=None):
        if not self.politique.autorise(request.url):
            log.warning("robots.txt interdit %s : requête non envoyée", request.url)
            raise IgnoreRequest(f"robots.txt : {request.url}")
        request.meta["vigie_debut"] = time.perf_counter()
        return None

    def process_response(self, request, response, spider=None):
        debut = request.meta.get("vigie_debut", time.perf_counter())
        self.base.requete("wouri", request.url, response.status, len(response.body),
                          int((time.perf_counter() - debut) * 1000))
        if response.status in STATUTS_A_REPRENDRE:
            essai = request.meta.get("vigie_reprises", 0)
            if essai < MAX_REPRISES:
                attente = lire_retry_after(response.headers.get("Retry-After", b"").decode() or None, essai)
                log.warning("%s sur %s : attente %.1f s avant toute nouvelle requête", response.status,
                            request.url, attente)
                self._bloquer_creneau(request, attente)
                nouvelle = request.replace(dont_filter=True)
                nouvelle.meta["vigie_reprises"] = essai + 1
                return nouvelle
        return response

    def _bloquer_creneau(self, request, attente):
        """Retarde le créneau de téléchargement de l'hôte : aucune requête ne part avant `attente` s."""
        downloader = self.crawler.engine.downloader
        cle = downloader.get_slot_key(request)
        creneau = downloader.slots.get(cle)
        if creneau is not None:
            # Scrapy attend (delay - (maintenant - lastseen)) : lastseen dans le futur = attente supplémentaire
            creneau.lastseen = max(creneau.lastseen, time.monotonic() + attente)

"""Réglages Scrapy de la mission 2.

La politesse n'est PAS laissée aux mécanismes internes de Scrapy : elle passe par le module commun
de la mission 1 (vigie.collecte.Politique), branché par PolitesseMiddleware.
"""
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from vigie.config import Config  # noqa: E402

_cfg = Config()

BOT_NAME = "vigie_scrapy"
SPIDER_MODULES = ["vigie_scrapy.spiders"]
NEWSPIDER_MODULE = "vigie_scrapy.spiders"

USER_AGENT = _cfg.ua_wouri                      # VigieWouri/1.0 (+CODE_GROUPE; courriel)
ROBOTSTXT_OBEY = False                          # remplacé par PolitesseMiddleware (module commun M1)
CONCURRENT_REQUESTS_PER_DOMAIN = _cfg.simultanees_wouri
DOWNLOAD_DELAY = _cfg.delai_wouri               # relevé au Crawl-delay par le middleware
DOWNLOAD_DELAY_JITTER = 0                 # pas de variation aléatoire : sinon le Crawl-delay serait violé
# 429 et 503 sont gérés par le middleware (Retry-After / 5 s), pas par le RetryMiddleware de Scrapy
RETRY_HTTP_CODES = [500, 502, 504, 522, 524, 408]
HTTPERROR_ALLOWED_CODES = [404]

DOWNLOADER_MIDDLEWARES = {
    "vigie_scrapy.middlewares.PolitesseMiddleware": 50,
}
ITEM_PIPELINES = {
    "vigie_scrapy.pipelines.ValidationPipeline": 100,
    "vigie_scrapy.pipelines.SQLitePipeline": 200,
}

LOG_LEVEL = "INFO"
TELNETCONSOLE_ENABLED = False
FEED_EXPORT_ENCODING = "utf-8"

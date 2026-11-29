# Projet Scrapy (Mission 2) : responsable Chef

Lancement seul : `cd scrapy_vigie` puis `python -m scrapy crawl marketplace`
(ou via la commande unique : `python -m vigie --seulement annonces`).

| Fichier | Rôle |
|---|---|
| `vigie_scrapy/spiders/marketplace.py` | Pagination des annonces -> fiches -> pages partenaires ; JSON-LD, srcset, jetons `wouri-controle` |
| `vigie_scrapy/middlewares.py` | Branche le module commun M1 (`vigie.collecte.Politique`) : robots.txt lu avant tout, adresses interdites jamais envoyées, délai = max(délai, Crawl-delay), 429/503 -> Retry-After ou 5 s minimum qui retarde aussi les suivantes, chaque requête dans `requetes` |
| `vigie_scrapy/pipelines.py` | Validation Pydantic (`vigie.modeles`), rejets dans `rejets` ; enregistrement SQLite sans doublon (annonces, partenaires, photos, controles) |
| `vigie_scrapy/settings.py` | User-Agent `VigieWouri/1.0 (+CODE_GROUPE; courriel)`, concurrence, pas de délai aléatoire |

Choix : `ROBOTSTXT_OBEY = False` car le robots.txt est géré par le module commun (exigence M1),
pas par le mécanisme interne de Scrapy. Les photos suivantes de la galerie (chargées en JavaScript
au défilement) ne sont pas dans le HTML : elles sont découvertes par Playwright (mission 3).
Le prix saisi est celui des données de la page (JSON-LD), jamais celui affiché dans une image.

Essai du 29/11/2026 (site en mode entraînement G00) : 146 annonces, 9 partenaires, 492 photos
(3 tailles : 400, 800, 1200 px), 169 jetons, 0 rejet, 170 requêtes en 169 s (Crawl-delay de 1 s respecté),
seconde exécution le même jour : aucun doublon.

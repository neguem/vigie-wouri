"""Mission 2 : collecte des annonces avec Scrapy.

Responsable : Chef
À faire :
Lancer le projet Scrapy du dossier scrapy_vigie/ (par ex. subprocess `scrapy crawl marketplace`).
Le projet Scrapy doit :
- suivre la pagination de la place de marché (~150 annonces), puis les fiches et les PAGES PARTENAIRES ;
- valider chaque annonce avec vigie.modeles.Annonce (Pydantic) ; rejets -> table rejets ;
- enregistrer via des pipelines dans SQLite (tables annonces, partenaires) avec la date de collecte ;
- relever TOUTES les photos dans TOUTES les tailles du srcset -> table photos(annonce, url, largeur) ;
- enregistrer chaque jeton de contrôle -> base.controle(chemin, jeton, source) (table controles) ;
- passer par la mission 1 : middleware qui réutilise vigie.collecte.Politique (robots.txt, Crawl-delay,
  Retry-After / 5 s, table requetes) et le User-Agent cfg.ua_wouri.
"""


def executer(ctx) -> dict:
    """ctx.cfg : Config, ctx.base : Base, ctx.collecteur() : client de la mission 1.
    Peut être `async def`. Retourner un petit bilan, ex. {"annonces": 150, "rejets": 2}."""
    raise NotImplementedError

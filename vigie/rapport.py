"""Mission 6 : rapport de l'exécution (HTML ou Markdown).

Responsable : Chef
À faire :
Produire dans cfg.dossier_rapports un rapport qui présente : nombre d'annonces, d'images et de captures traitées ;
annonces signalées AVEC leur capture (miniature, voir asi/miniatures.py) ; photos contenant une position GPS ;
images Commons retenues avec leur mention de crédit ; erreurs de l'exécution (table etapes).
Il lit uniquement la base : aucune requête.
"""


def executer(ctx) -> dict:
    """ctx.cfg : Config, ctx.base : Base, ctx.collecteur() : client de la mission 1.
    Peut être `async def`. Retourner un petit bilan, ex. {"annonces": 150, "rejets": 2}."""
    raise NotImplementedError

"""Mission 5 : photos presque identiques.

Responsable : Lux_ou
À faire :
- Comparer les empreintes perceptuelles (colonne photos.phash) entre annonces DIFFÉRENTES ;
  distance de Hamming <= seuil (à justifier) -> table suspects (motif='photo', detail=autre annonce).
"""


def executer(ctx) -> dict:
    """ctx.cfg : Config, ctx.base : Base, ctx.collecteur() : client de la mission 1.
    Peut être `async def`. Retourner un petit bilan, ex. {"annonces": 150, "rejets": 2}."""
    raise NotImplementedError

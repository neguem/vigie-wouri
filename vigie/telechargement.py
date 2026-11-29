"""Mission 4 : téléchargement asynchrone des photos (asyncio + httpx2).

Responsable : Daryl
À faire :
Pour chaque ligne de la table photos, via
`async with ctx.collecteur() as c: async with c.flux("wouri", url, headers) as r:` :
- reprendre après une erreur temporaire (429/503/réseau déjà gérés par la mission 1) ;
- envoyer If-None-Match avec l'ETag connu : 304 = image inchangée, ne pas retélécharger ;
- vérifier Content-Type (image/*) et Content-Length annoncés AVANT d'écrire ; refuser le reste ;
- écrire le fichier PAR BLOCS (r.aiter_bytes()), sans tout charger en mémoire ;
- calculer SHA-256 et une empreinte perceptuelle (imagehash.phash) ;
- lire les EXIF (appareil, date, position GPS) -> colonnes de la table photos ;
- jetons présents dans les métadonnées d'image -> table controles.
"""


def executer(ctx) -> dict:
    """ctx.cfg : Config, ctx.base : Base, ctx.collecteur() : client de la mission 1.
    Peut être `async def`. Retourner un petit bilan, ex. {"annonces": 150, "rejets": 2}."""
    raise NotImplementedError

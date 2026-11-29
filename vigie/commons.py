"""Mission 4 : images libres de Wikimedia Commons.

Responsable : Daryl
À faire :
- Interroger l'API (cfg.url_commons, source "commons") sur les catégories de Douala, Yaoundé et Bafoussam,
  en gérant la CONTINUATION (paramètre continue) ; 3 requêtes simultanées au plus (déjà borné par la mission 1).
- Miniatures d'au plus 800 px de large (iiurlwidth=800), téléchargées par blocs comme les photos.
- Ne garder que les licences autorisées : domaine public, CC0, CC BY, CC BY-SA.
- Générer la mention de crédit (auteur, licence, lien vers la page de description) -> table commons.
"""


def executer(ctx) -> dict:
    """ctx.cfg : Config, ctx.base : Base, ctx.collecteur() : client de la mission 1.
    Peut être `async def`. Retourner un petit bilan, ex. {"annonces": 150, "rejets": 2}."""
    raise NotImplementedError

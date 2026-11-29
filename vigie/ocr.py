"""Mission 5 : lecture des captures (Tesseract).

Responsable : Lux_ou
À faire :
- Lire avec Tesseract (pytesseract ; Tesseract doit être installé sur la machine) le prix affiché sur chaque
  capture, avec le MEILLEUR prétraitement trouvé dans le volet IA (ia/pretraitements.py).
- Comparer au prix saisi (table annonces) -> table verifications(annonce, prix_saisi, prix_lu, ecart, statut).
- Annonce suspecte si prix lu != prix saisi -> table suspects (motif='prix').
"""


def executer(ctx) -> dict:
    """ctx.cfg : Config, ctx.base : Base, ctx.collecteur() : client de la mission 1.
    Peut être `async def`. Retourner un petit bilan, ex. {"annonces": 150, "rejets": 2}."""
    raise NotImplementedError

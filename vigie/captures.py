"""Mission 3 : rendu dynamique et captures d'écran (Playwright).

Responsable : Dorian
À faire :
- Ouvrir chaque fiche d'annonce comme un acheteur (User-Agent cfg.ua_wouri).
- Faire défiler la galerie jusqu'au chargement de TOUTES les photos (chargées en JS au défilement),
  attendre la fin du rendu (y compris les éléments canvas des bandeaux promotionnels).
- Capturer le BLOC de l'annonce, avec une taille de fenêtre et un facteur d'échelle FIXES
  (ex. viewport 1280x900, device_scale_factor=1) pour comparer d'un jour à l'autre.
- Photos découvertes ici -> compléter la table photos (decouverte_par='playwright').
- Table captures(annonce, chemin, sha256, date, url, navigateur) ; fichiers dans cfg.dossier_captures.
- Jetons visibles seulement dans le rendu : à relever -> table controles.
- Respecter robots.txt et le débit : vérifier chaque URL avec la Politique de la mission 1.
"""


def executer(ctx) -> dict:
    """ctx.cfg : Config, ctx.base : Base, ctx.collecteur() : client de la mission 1.
    Peut être `async def`. Retourner un petit bilan, ex. {"annonces": 150, "rejets": 2}."""
    raise NotImplementedError

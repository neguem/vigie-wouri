"""Mission 3 : espace partenaire et API interne.

Responsable : Dorian
À faire :
- Se connecter à l'espace partenaire (cfg.identifiant, cfg.mot_de_passe, lus dans .env).
- Identifier (onglet Réseau du navigateur) la requête de l'API interne qui alimente le tableau de bord.
- La REJOUER directement avec un client HTTP :
  `async with ctx.collecteur() as c: await c.post(...); await c.get(...)` (cookies conservés).
- Enregistrer les statistiques obtenues -> table stats_partenaire.
"""


def executer(ctx) -> dict:
    """ctx.cfg : Config, ctx.base : Base, ctx.collecteur() : client de la mission 1.
    Peut être `async def`. Retourner un petit bilan, ex. {"annonces": 150, "rejets": 2}."""
    raise NotImplementedError

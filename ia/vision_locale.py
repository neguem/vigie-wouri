"""Partie optionnelle : modèle de vision local (Ollama).

Responsable : Lux_ou
À faire :
Modèle local (Qwen3-VL ou Gemma 3, 2 à 4 milliards de paramètres) ; AUCUNE capture envoyée en ligne.
Raisonnement désactivé, réponse JSON imposée par un schéma : titre lu, prix affiché, bandeau promotionnel,
présence d'une personne ; validée par Pydantic, réponse invalide journalisée sans bloquer.
Tableau : taux de prix bien lus et temps moyen par capture, modèle vs OCR ; nom, taille, version du modèle,
machine. Lister les annonces dont l'image contient un texte destiné à tromper le modèle, et prouver par un test
que la Vigie ne change JAMAIS le statut d'une annonce sur la seule foi du modèle.
"""

if __name__ == "__main__":
    raise SystemExit("À FAIRE (Lux_ou)")

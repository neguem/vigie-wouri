"""Volet ASI : alerte en cas d'échec de la collecte.

Responsable : Chef
À faire :
Appelée par systemd (OnFailure=) ou cron quand `python -m vigie` renvoie 1 : envoyer une alerte
(courriel, webhook, ou au minimum fichier d'alerte + journal système) avec la dernière erreur de la table etapes.
"""

if __name__ == "__main__":
    raise SystemExit("À FAIRE (Chef)")

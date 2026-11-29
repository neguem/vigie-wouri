"""Volet ASI : alerte en cas d'échec de la collecte (responsable : Chef).

Déclenchée quand `python -m vigie` renvoie 1 (étape de collecte en échec) :
- par systemd : `OnFailure=vigie-alerte.service` dans asi/systemd/vigie.service ;
- par cron : `python -m vigie || python -m asi.alerte` (asi/crontab.txt).

Actions :
1. écrit logs/ALERTE_<date>.txt avec les erreurs de la dernière exécution (table etapes) ;
2. écrit le message sur la sortie d'erreur (visible dans `journalctl -u vigie-alerte`) ;
3. si VIGIE_ALERTE_WEBHOOK est défini dans .env, envoie le message en JSON à cette adresse
   (ex. un webhook de messagerie choisi par le groupe).
"""
import json
import sys
import time

import httpx2

from vigie.base import Base
from vigie.config import Config, env


def message_alerte(base: Base, groupe: str) -> str:
    derniere = base.lignes("SELECT execution FROM etapes ORDER BY rowid DESC LIMIT 1")
    if not derniere:
        return f"[Vigie {groupe}] Échec : aucune exécution enregistrée (la Vigie n'a pas démarré ?)."
    execution = derniere[0]["execution"]
    erreurs = base.lignes("SELECT etape, erreur FROM etapes WHERE execution = ? AND statut = 'erreur'",
                          (execution,))
    lignes = [f"[Vigie {groupe}] Échec de l'exécution {execution} ({len(erreurs)} étape(s) en erreur)"]
    lignes += [f"- {x['etape']} : {x['erreur']}" for x in erreurs]
    return "\n".join(lignes)


def main():
    cfg = Config().preparer()
    texte = message_alerte(Base(cfg.base_sqlite), cfg.groupe)
    fichier = cfg.dossier_logs / f"ALERTE_{time.strftime('%Y-%m-%d_%H%M%S')}.txt"
    fichier.write_text(texte + "\n", encoding="utf-8")
    print(texte, file=sys.stderr)

    webhook = env("VIGIE_ALERTE_WEBHOOK")
    if webhook:
        try:
            httpx2.post(webhook, content=json.dumps({"text": texte}),
                        headers={"Content-Type": "application/json"}, timeout=15)
        except httpx2.HTTPError as e:   # l'alerte ne doit jamais planter elle-même
            print(f"Webhook injoignable : {e}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

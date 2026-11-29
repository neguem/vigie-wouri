# Mise en exploitation de la Vigie (volet ASI, responsable : Chef)

Cible : WSL (Ubuntu, systemd activé) ou machine virtuelle Linux. Sous WSL, activer systemd une fois :
ajouter `[boot]` puis `systemd=true` dans `/etc/wsl.conf`, puis `wsl --shutdown` depuis Windows.

## 1. Installation
```bash
sudo apt install python3-venv sqlite3 tesseract-ocr logrotate
sudo useradd --system --create-home --shell /usr/sbin/nologin vigie
sudo git clone <adresse du dépôt> /opt/vigie && sudo chown -R vigie: /opt/vigie
cd /opt/vigie && sudo -u vigie python3 -m venv .venv
sudo -u vigie .venv/bin/pip install -r requirements.txt
sudo -u vigie .venv/bin/python -m playwright install chromium
sudo -u vigie cp .env.example .env && sudo chmod 600 .env    # puis remplir
```

## 2. Exécution planifiée, alerte, sauvegarde, purge (timers systemd)
```bash
sudo cp asi/systemd/*.service asi/systemd/*.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now vigie.timer vigie-sauvegarde.timer vigie-purge.timer
systemctl list-timers 'vigie*'          # prochaines exécutions
```
| Unité | Rôle | Quand |
|---|---|---|
| `vigie.timer` -> `vigie.service` | exécution complète (`python -m vigie`) | chaque jour 06:00 |
| `vigie-alerte.service` | alerte (`python -m asi.alerte`), lancée par `OnFailure=` si la collecte échoue | sur échec |
| `vigie-sauvegarde.timer` | `asi/sauvegarde.sh` | chaque jour 07:30 |
| `vigie-purge.timer` | `python -m asi.purge --jours 30` | chaque dimanche 05:00 |

Sans systemd : `crontab -e` avec les lignes de `asi/crontab.txt`.

## 3. Rotation des journaux
```bash
sudo cp asi/logrotate.conf /etc/logrotate.d/vigie
sudo logrotate --debug /etc/logrotate.d/vigie    # vérification sans rien modifier
```

## 4. Vérifications à faire (et à noter dans resultats.md)
```bash
sudo systemctl start vigie.service && journalctl -u vigie -n 50      # exécution à la main
sudo -u vigie VIGIE_SAUVEGARDES=/tmp/test_sauv bash asi/sauvegarde.sh  # sauvegarde
# test de l'alerte : provoquer un échec (site arrêté) puis
journalctl -u vigie-alerte -n 20 && ls /opt/vigie/logs/ALERTE_*
sudo -u vigie .venv/bin/python -m asi.purge --simulation              # purge à blanc
```

## 5. Restauration d'une sauvegarde (à tester une fois)
```bash
sudo systemctl stop vigie.timer
gunzip -c /var/backups/vigie/vigie_AAAA-MM-JJ.db.gz > /tmp/vigie.db
sqlite3 /tmp/vigie.db 'PRAGMA integrity_check; SELECT COUNT(*) FROM annonces;'
sudo -u vigie cp /tmp/vigie.db /opt/vigie/donnees/vigie.db
sudo systemctl start vigie.timer
```

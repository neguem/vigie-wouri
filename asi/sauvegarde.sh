#!/usr/bin/env bash
# Sauvegarde quotidienne de la base (Chef). A planifier (timer ou cron) et a TESTER (restauration).
set -euo pipefail
DEST=/var/backups/vigie
mkdir -p "$DEST"
sqlite3 /opt/vigie/donnees/vigie.db ".backup '$DEST/vigie_$(date +%F).db'"
find "$DEST" -name 'vigie_*.db' -mtime +14 -delete

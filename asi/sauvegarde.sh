#!/usr/bin/env bash
# Sauvegarde quotidienne de la base de la Vigie (responsable : Chef).
# Planifiée par asi/systemd/vigie-sauvegarde.timer (ou cron). Restauration : voir asi/INSTALLATION.md.
set -euo pipefail
SOURCE=${VIGIE_BASE:-/opt/vigie/donnees/vigie.db}
DEST=${VIGIE_SAUVEGARDES:-/var/backups/vigie}
GARDER_JOURS=${VIGIE_GARDER_JOURS:-14}

mkdir -p "$DEST"
CIBLE="$DEST/vigie_$(date +%F).db"
# .backup : copie cohérente même si la Vigie écrit dans la base au même moment
sqlite3 "$SOURCE" ".backup '$CIBLE'"
# vérification immédiate : une sauvegarde illisible ne compte pas
if [ "$(sqlite3 "$CIBLE" 'PRAGMA integrity_check;')" != "ok" ]; then
    echo "Sauvegarde corrompue : $CIBLE" >&2
    exit 1
fi
gzip -f "$CIBLE"
find "$DEST" -name 'vigie_*.db.gz' -mtime +"$GARDER_JOURS" -delete
echo "Sauvegarde OK : $CIBLE.gz ($(du -h "$CIBLE.gz" | cut -f1))"

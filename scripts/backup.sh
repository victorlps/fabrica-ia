#!/usr/bin/env bash
# Fábrica 4.0 — PostgreSQL Backup
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
BACKUP_DIR="$ROOT_DIR/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/fabrica_${TIMESTAMP}.sql.gz"
KEEP=10

mkdir -p "$BACKUP_DIR"

source "$ROOT_DIR/.env"

echo "[$(date)] Starting backup..."
docker exec fabrica-postgres pg_dumpall -U "$POSTGRES_USER" \
    | gzip > "$BACKUP_FILE"

echo "[$(date)] Backup saved: $BACKUP_FILE ($(du -sh "$BACKUP_FILE" | cut -f1))"

# Rotate: keep only the last $KEEP backups
ls -t "$BACKUP_DIR"/fabrica_*.sql.gz 2>/dev/null | tail -n +"$((KEEP + 1))" | xargs -r rm --
echo "[$(date)] Backup rotation complete. Kept last $KEEP backups."

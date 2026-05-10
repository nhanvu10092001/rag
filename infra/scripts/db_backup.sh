#!/bin/bash
# Backup script for PostgreSQL

BACKUP_DIR="/backup/postgres"
CONTAINER_NAME="-postgres"
DB_NAME=""
DB_USER="postgres"

mkdir -p "$BACKUP_DIR"

DATE=$(date +%Y-%m-%d_%H-%M-%S)
BACKUP_FILE="$BACKUP_DIR/db_backup_$DATE.sql.gz"

echo "Starting database backup to $BACKUP_FILE..."

# Assuming docker is available and we're on the host machine, or this runs as a cron
docker exec -t "$CONTAINER_NAME" pg_dump -U "$DB_USER" "$DB_NAME" | gzip > "$BACKUP_FILE"

if [ $? -eq 0 ]; then
  echo "Backup successful: $BACKUP_FILE"
  # Keep only the last 7 days of backups
  find "$BACKUP_DIR" -type f -name "*.sql.gz" -mtime +7 -delete
  echo "Old backups cleaned up."
else
  echo "Backup failed!"
  exit 1
fi

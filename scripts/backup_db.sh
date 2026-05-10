#!/bin/bash
# Backup script for  PostgreSQL Database
# This script creates a compressed dump of the database.
# It can be run as a cron job, e.g., daily at 2 AM:
# 0 2 * * * /path/to//scripts/backup_db.sh >> /var/log/_backup.log 2>&1

# Configuration
DB_CONTAINER="_db"
DB_USER="postgres"
DB_NAME=""
BACKUP_DIR="$(pwd)/backups"
DATE=$(date +%Y-%m-%d_%H-%M-%S)
BACKUP_FILE="$BACKUP_DIR/_db_$DATE.sql.gz"
RETENTION_DAYS=7

# Ensure backup directory exists
mkdir -p "$BACKUP_DIR"

echo "================================================="
echo "Starting database backup at $(date)"
echo "Target: $BACKUP_FILE"

# Run pg_dump inside the docker container and compress the output
if docker exec "$DB_CONTAINER" pg_dump -U "$DB_USER" -d "$DB_NAME" | gzip > "$BACKUP_FILE"; then
    echo "Backup completed successfully!"
    echo "File size: $(du -sh "$BACKUP_FILE" | cut -f1)"
else
    echo "ERROR: Backup failed!"
    exit 1
fi

# Clean up old backups
echo "Cleaning up backups older than $RETENTION_DAYS days..."
find "$BACKUP_DIR" -type f -name "_db_*.sql.gz" -mtime +$RETENTION_DAYS -delete
echo "Cleanup complete."
echo "================================================="

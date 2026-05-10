#!/bin/bash
# 
#  Platform Backup Script
# This script performs automated backups of PostgreSQL and MinIO.
# Designed to be run via cron (e.g., daily at 2 AM).

# Stop on errors
set -e

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/opt//backups}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
DATE=$(date +"%Y%m%d_%H%M%S")
DB_CONTAINER="_db"
MINIO_CONTAINER="_minio"

echo "========================================="
echo "Starting  Backup: $DATE"
echo "Backup Directory: $BACKUP_DIR"
echo "Retention Policy: $RETENTION_DAYS days"
echo "========================================="

# Create backup directories
mkdir -p "$BACKUP_DIR/postgres"
mkdir -p "$BACKUP_DIR/minio"

# ---------------------------------------------------------
# 1. PostgreSQL Backup
# ---------------------------------------------------------
echo ">> Backing up PostgreSQL..."
PG_BACKUP_FILE="$BACKUP_DIR/postgres/db_backup_$DATE.sql.gz"

# We assume POSTGRES_USER and POSTGRES_DB are standard 'postgres' and ''
# If defined in .env, you should source it or pass explicitly
DB_USER=${POSTGRES_USER:-postgres}
DB_NAME=${POSTGRES_DB:-}

if docker ps | grep -q "$DB_CONTAINER"; then
  docker exec -t "$DB_CONTAINER" pg_dump -U "$DB_USER" -d "$DB_NAME" | gzip > "$PG_BACKUP_FILE"
  echo "   [OK] PostgreSQL backup saved to $PG_BACKUP_FILE"
else
  echo "   [ERROR] Container $DB_CONTAINER is not running. Skipping DB backup."
fi

# ---------------------------------------------------------
# 2. MinIO (File Storage) Backup
# ---------------------------------------------------------
echo ">> Backing up MinIO..."
MINIO_BACKUP_DIR="$BACKUP_DIR/minio/minio_backup_$DATE"
MINIO_TAR_FILE="$BACKUP_DIR/minio/minio_backup_$DATE.tar.gz"

if docker ps | grep -q "$MINIO_CONTAINER"; then
  # Temporarily copy the MinIO data directory from the container
  docker cp "$MINIO_CONTAINER":/data "$MINIO_BACKUP_DIR"
  
  # Compress the backup and remove the raw copy
  tar -czf "$MINIO_TAR_FILE" -C "$BACKUP_DIR/minio" "minio_backup_$DATE"
  rm -rf "$MINIO_BACKUP_DIR"
  
  echo "   [OK] MinIO backup saved to $MINIO_TAR_FILE"
else
  echo "   [ERROR] Container $MINIO_CONTAINER is not running. Skipping MinIO backup."
fi

# ---------------------------------------------------------
# 3. Retention Policy Enforcement
# ---------------------------------------------------------
echo ">> Applying retention policy (keeping last $RETENTION_DAYS days)..."
find "$BACKUP_DIR/postgres" -name "db_backup_*.sql.gz" -type f -mtime +$RETENTION_DAYS -delete
find "$BACKUP_DIR/minio" -name "minio_backup_*.tar.gz" -type f -mtime +$RETENTION_DAYS -delete

echo "========================================="
echo "Backup Completed Successfully!"
echo "========================================="

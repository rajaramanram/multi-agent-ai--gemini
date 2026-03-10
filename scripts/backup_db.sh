#!/bin/bash
# Database backup script

set -e

BACKUP_DIR="./backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/postgres_${TIMESTAMP}.sql"

mkdir -p "${BACKUP_DIR}"

pg_dump -h localhost -U agentic_user -d agentic_rag > "${BACKUP_FILE}"

echo "Database backed up to ${BACKUP_FILE}"

#!/usr/bin/env bash
set -euo pipefail

# Daily backup script for SPR Infra Homes ERP (PostgreSQL dump + media_data volume).
# Usage: ./deploy/backup.sh [backup_dir]

BACKUP_DIR="${1:-${HOME}/backups/spr-erp}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"

if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
  COMPOSE="docker compose"
else
  COMPOSE="docker-compose"
fi

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

POSTGRES_USER="${POSTGRES_USER:-spr_admin}"
POSTGRES_DB="${POSTGRES_DB:-spr_infra_erp}"

mkdir -p "${BACKUP_DIR}"

echo "[backup] Dumping PostgreSQL database '${POSTGRES_DB}'..."
${COMPOSE} -f "${COMPOSE_FILE}" exec -T postgres \
  pg_dump -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" --no-owner --no-acl \
  | gzip -c > "${BACKUP_DIR}/db_${TIMESTAMP}.sql.gz"

echo "[backup] Archiving media_data volume..."
MEDIA_VOLUME="$(docker volume ls --format '{{.Name}}' | grep -E '(^|_)media_data$' | head -n 1 || true)"
if [[ -n "${MEDIA_VOLUME}" ]]; then
  docker run --rm \
    -v "${MEDIA_VOLUME}:/source:ro" \
    -v "${BACKUP_DIR}:/backup" \
    alpine:3.20 \
    tar -czf "/backup/media_${TIMESTAMP}.tar.gz" -C /source .
else
  echo "[backup] Warning: media_data Docker volume not found; skipping media archive."
fi

echo "[backup] Pruning backups older than 14 days..."
find "${BACKUP_DIR}" -type f \( -name "db_*.sql.gz" -o -name "media_*.tar.gz" \) -mtime +14 -delete

echo "[backup] Done -> ${BACKUP_DIR}"

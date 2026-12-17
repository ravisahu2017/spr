#!/usr/bin/env sh
set -eu

# Daily backup script for SPR Infra Homes ERP (PostgreSQL dump + media_data volume).
# POSIX-sh compatible so it runs cleanly under `sh`, `bash`, and default `cron`.
# Usage: ./deploy/backup.sh [backup_dir]

BACKUP_DIR="${1:-${HOME}/backups/spr-erp}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  DOCKER_BIN="docker"
else
  DOCKER_BIN="sudo docker"
fi

if ${DOCKER_BIN} compose version >/dev/null 2>&1; then
  COMPOSE="${DOCKER_BIN} compose"
elif command -v docker-compose >/dev/null 2>&1; then
  if docker info >/dev/null 2>&1; then
    COMPOSE="docker-compose"
  else
    COMPOSE="sudo docker-compose"
  fi
else
  echo "[backup] Error: Docker Compose is not installed." >&2
  exit 1
fi

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

POSTGRES_USER="${POSTGRES_USER:-spr_admin}"
POSTGRES_DB="${POSTGRES_DB:-spr_infra_erp}"

mkdir -p "${BACKUP_DIR}"
TMP_SQL="${BACKUP_DIR}/db_${TIMESTAMP}.sql"
rm -f "${TMP_SQL}" "${TMP_SQL}.gz"

echo "[backup] Dumping PostgreSQL database '${POSTGRES_DB}'..."
if ! ${COMPOSE} -f "${COMPOSE_FILE}" exec -T postgres \
  pg_dump -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" --no-owner --no-acl > "${TMP_SQL}"; then
  rm -f "${TMP_SQL}"
  echo "[backup] Error: pg_dump failed." >&2
  exit 1
fi
gzip -f "${TMP_SQL}"

echo "[backup] Archiving media_data volume..."
MEDIA_VOLUME="$(${DOCKER_BIN} volume ls --format '{{.Name}}' | grep -E '(^|_)media_data$' | head -n 1 || true)"
if [ -n "${MEDIA_VOLUME}" ]; then
  ${DOCKER_BIN} run --rm \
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

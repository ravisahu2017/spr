#!/usr/bin/env bash
# ==============================================================================
# SPR Infra Homes ERP - Remote VM Deployment Runner
# Executed on the target OCI VM (typically invoked by deploy/deploy.sh after rsync).
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_APP_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

DEPLOY_DIR="${DEPLOY_DIR:-${DEFAULT_APP_DIR}}"
DEPLOY_HOST="${DEPLOY_HOST:-}"
APP_DOMAIN="${APP_DOMAIN:-}"
APP_WWW_DOMAIN="${APP_WWW_DOMAIN:-}"
SKIP_MIGRATE="${SKIP_MIGRATE:-false}"

cd "${DEPLOY_DIR}"

FIRST_RUN="false"
if [[ ! -f .env ]]; then
  FIRST_RUN="true"
  echo ">> Generating initial production .env..."
  PG_PASS="$(openssl rand -hex 16)"
  APP_SECRET="$(openssl rand -hex 32)"

  if [[ -n "${APP_DOMAIN}" ]]; then
    CADDY_SITE="${APP_DOMAIN}"
    CORS_ORIGINS="https://${APP_DOMAIN}"
    COOKIE_SECURE="true"
  else
    CADDY_SITE=":80"
    CORS_ORIGINS="http://${DEPLOY_HOST:-localhost}"
    COOKIE_SECURE="false"
  fi

  cat <<EOF > .env
POSTGRES_USER=spr_admin
POSTGRES_PASSWORD=${PG_PASS}
POSTGRES_DB=spr_infra_erp

APP_ENV=production
APP_SECRET_KEY=${APP_SECRET}
COOKIE_SECURE=${COOKIE_SECURE}
DATABASE_URL=postgresql+psycopg://spr_admin:${PG_PASS}@postgres:5432/spr_infra_erp
STORAGE_BACKEND=local
MEDIA_ROOT=/app/storage/media
CORS_ORIGINS=${CORS_ORIGINS}
UVICORN_WORKERS=2

CADDY_SITE=${CADDY_SITE}

NEXT_PUBLIC_API_URL=
INTERNAL_API_URL=http://backend:8000

POSTGRES_BIND_HOST=127.0.0.1
POSTGRES_PORT=5432
BACKEND_BIND_HOST=127.0.0.1
BACKEND_PORT=8000
FRONTEND_BIND_HOST=127.0.0.1
FRONTEND_PORT=3000
EOF
else
  echo ">> Preserving existing .env (DB credentials & sessions kept intact)."
  if [[ -n "${APP_DOMAIN}" ]]; then
    sed -i "s|^CADDY_SITE=.*|CADDY_SITE=${APP_DOMAIN}|" .env
    sed -i "s|^CORS_ORIGINS=.*|CORS_ORIGINS=https://${APP_DOMAIN}|" .env
    sed -i "s|^COOKIE_SECURE=.*|COOKIE_SECURE=true|" .env
  fi
fi

mkdir -p deploy/caddy.d
if [[ -n "${APP_DOMAIN}" ]] && [[ -n "${APP_WWW_DOMAIN}" ]]; then
  echo ">> Configuring ${APP_WWW_DOMAIN} -> https://${APP_DOMAIN} redirect..."
  cat <<EOF > deploy/caddy.d/www-redirect.caddy
${APP_WWW_DOMAIN} {
    redir https://${APP_DOMAIN}{uri} permanent
}
EOF
else
  rm -f deploy/caddy.d/www-redirect.caddy
fi

if sudo docker compose version >/dev/null 2>&1; then
  COMPOSE="sudo docker compose"
else
  COMPOSE="sudo docker-compose"
fi

echo ">> Building and starting Docker Compose stack (postgres, backend, frontend, caddy)..."
${COMPOSE} -f docker-compose.prod.yml up -d --build --remove-orphans </dev/null
${COMPOSE} -f docker-compose.prod.yml exec -T caddy caddy reload --config /etc/caddy/Caddyfile </dev/null >/dev/null 2>&1 \
  || ${COMPOSE} -f docker-compose.prod.yml restart caddy </dev/null

if [[ "${SKIP_MIGRATE}" != "true" ]]; then
  echo ">> Running Alembic migrations..."
  ${COMPOSE} -f docker-compose.prod.yml exec -T backend alembic upgrade head </dev/null
  CURRENT_LINE="$(${COMPOSE} -f docker-compose.prod.yml exec -T backend alembic current </dev/null | tr -d '\r' | tail -n 1 || true)"
  echo "   Alembic revision: ${CURRENT_LINE:-unknown}"
  if ! echo "${CURRENT_LINE}" | grep -q '(head)'; then
    echo "Error: Alembic DB revision is not at head (${CURRENT_LINE:-none})." >&2
    exit 1
  fi
fi

echo ">> Checking backend health..."
BACKEND_PORT="$(grep -E '^BACKEND_PORT=' .env | cut -d'=' -f2- || true)"
BACKEND_PORT="${BACKEND_PORT:-8000}"
HEALTHY="false"
for _ in $(seq 1 20); do
  if curl -fsS "http://127.0.0.1:${BACKEND_PORT}/api/v1/health" >/dev/null 2>&1; then
    HEALTHY="true"
    break
  fi
  sleep 2
done

if [[ "${HEALTHY}" != "true" ]]; then
  echo "Warning: Backend health check did not respond in time; recent logs:"
  ${COMPOSE} -f docker-compose.prod.yml logs --tail=40 backend
  exit 1
fi

echo ">> Container status:"
${COMPOSE} -f docker-compose.prod.yml ps

if [[ "${FIRST_RUN}" == "true" ]]; then
  echo ""
  echo ">> FIRST DEPLOY NOTE: Create your Owner login by running on the server:"
  echo "   cd ${DEPLOY_DIR} && ${COMPOSE} -f docker-compose.prod.yml exec backend python -m app.db.create_owner --name \"SPR Owner\" --phone \"9811000001\""
fi

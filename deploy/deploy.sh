#!/usr/bin/env bash
# ==============================================================================
# SPR Infra Homes ERP - Oracle Cloud Deployment Script
# Mirrors the Vlexa one-command OCI deployment workflow (rsync + Docker + Caddy)
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [[ -f "${SCRIPT_DIR}/.env.deploy" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "${SCRIPT_DIR}/.env.deploy"
  set +a
fi

# Configuration (override via deploy/.env.deploy, env vars, or CLI flags)
DEPLOY_HOST="${DEPLOY_HOST:-137.23.47.56}"
DEPLOY_USER="${DEPLOY_USER:-ubuntu}"
DEPLOY_KEY="${DEPLOY_KEY:-}"
DEPLOY_DIR="${DEPLOY_DIR:-apps/spr-erp}"
DEPLOY_PORT="${DEPLOY_PORT:-22}"
APP_DOMAIN="${APP_DOMAIN:-}"
APP_WWW_DOMAIN="${APP_WWW_DOMAIN:-}"
SKIP_MIGRATE="false"

# Terminal Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

usage() {
  cat <<EOF
Usage: ./deploy/deploy.sh [options]

Options:
  --host <ip_or_domain>   Remote VM IP or hostname (default: ${DEPLOY_HOST})
  --user <ssh_user>       SSH user (default: ${DEPLOY_USER})
  --key  <path_to_key>    SSH private key path (or set DEPLOY_KEY in deploy/.env.deploy)
  --dir  <remote_dir>     Remote app directory relative to \$HOME (default: ${DEPLOY_DIR})
  --domain <domain>       Public domain for automatic HTTPS via Caddy (optional)
  --www <www_domain>      Optional www domain redirecting to https://<domain>
  --port <ssh_port>       SSH port (default: 22)
  --skip-migrate          Skip 'alembic upgrade head' after restart
  -h, --help              Show this help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --host)   DEPLOY_HOST="${2:-}"; shift 2 ;;
    --user)   DEPLOY_USER="${2:-}"; shift 2 ;;
    --key)    DEPLOY_KEY="${2:-}"; shift 2 ;;
    --dir)    DEPLOY_DIR="${2:-}"; shift 2 ;;
    --domain) APP_DOMAIN="${2:-}"; shift 2 ;;
    --www)    APP_WWW_DOMAIN="${2:-}"; shift 2 ;;
    --port)   DEPLOY_PORT="${2:-}"; shift 2 ;;
    --skip-migrate) SKIP_MIGRATE="true"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo -e "${RED}Unknown option: $1${NC}" >&2; usage; exit 1 ;;
  esac
done

if [[ -z "${DEPLOY_HOST}" ]]; then
  echo -e "${RED}Error: DEPLOY_HOST is required.${NC}" >&2
  exit 1
fi

if [[ "${DEPLOY_DIR}" == /Users/* ]]; then
  echo -e "${RED}Error: DEPLOY_DIR resolved to a macOS path ('${DEPLOY_DIR}').${NC}" >&2
  echo "In deploy/.env.deploy, do not use unquoted '~/...'. Use:" >&2
  echo "  DEPLOY_DIR=apps/spr-erp" >&2
  exit 1
fi

# Auto-discover oracle_cloud.key like vlexa if DEPLOY_KEY was not explicitly provided
if [[ -z "${DEPLOY_KEY}" ]]; then
  for candidate in \
    "${REPO_ROOT}/../oracle_cloud.key" \
    "${REPO_ROOT}/../../oracle_cloud.key" \
    "${HOME}/.ssh/oracle_cloud.key"; do
    if [[ -f "${candidate}" ]]; then
      DEPLOY_KEY="${candidate}"
      break
    fi
  done
fi

if [[ -z "${DEPLOY_KEY}" ]]; then
  echo -e "${RED}Error: SSH key not configured.${NC}" >&2
  echo "Set DEPLOY_KEY in deploy/.env.deploy, pass --key <path>, or place oracle_cloud.key in parent dir." >&2
  exit 1
fi

DEPLOY_KEY="${DEPLOY_KEY/#\~/$HOME}"
if [[ ! -f "${DEPLOY_KEY}" ]]; then
  echo -e "${RED}Error: SSH key not found at '${DEPLOY_KEY}'.${NC}" >&2
  exit 1
fi

chmod 400 "${DEPLOY_KEY}"

echo -e "${BLUE}======================================================================${NC}"
echo -e "${BLUE}  Deploying SPR Infra Homes ERP -> ${DEPLOY_USER}@${DEPLOY_HOST}${NC}"
echo -e "${BLUE}======================================================================${NC}"
echo -e "${GREEN}✓ Verified SSH key permissions (400) at ${DEPLOY_KEY}${NC}"

SSH_OPTS=(-p "${DEPLOY_PORT}" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 -i "${DEPLOY_KEY}")
SSH_CMD="ssh ${SSH_OPTS[*]}"
REMOTE="${DEPLOY_USER}@${DEPLOY_HOST}"

# 1. Test SSH Connectivity
echo -e "${YELLOW}Testing connection to ${REMOTE}...${NC}"
if ! ssh "${SSH_OPTS[@]}" "${REMOTE}" "echo '✓ SSH connection successful'"; then
  echo -e "${RED}❌ Failed to connect to ${DEPLOY_HOST} via SSH.${NC}"
  echo "Verify the OCI instance is Running and TCP port ${DEPLOY_PORT} is open in Security List."
  exit 1
fi

# 2. Ensure VM requirements (Docker, make, rsync, firewall, swap) are installed
echo -e "\n${YELLOW}🔧 Verifying VM requirements via setup_vm.sh...${NC}"
bash "${SCRIPT_DIR}/setup_vm.sh" \
  --host "${DEPLOY_HOST}" \
  --user "${DEPLOY_USER}" \
  --key "${DEPLOY_KEY}" \
  --port "${DEPLOY_PORT}"

# 3. Ensure remote dir exists and synchronize codebase
echo -e "\n${YELLOW}📦 Syncing project files to ${REMOTE}:${DEPLOY_DIR}...${NC}"
ssh "${SSH_OPTS[@]}" "${REMOTE}" "mkdir -p '${DEPLOY_DIR}'"

rsync -avz --delete --progress \
  -e "${SSH_CMD}" \
  --include='.env.prod.example' \
  --exclude='.git/' \
  --exclude='.DS_Store' \
  --exclude='.env' \
  --exclude='.env.*' \
  --exclude='node_modules/' \
  --exclude='.next/' \
  --exclude='out/' \
  --exclude='dist/' \
  --exclude='__pycache__/' \
  --exclude='.pytest_cache/' \
  --exclude='.venv/' \
  --exclude='venv/' \
  --exclude='storage/' \
  --exclude='deploy/caddy.d/*.caddy' \
  --exclude='*.tsbuildinfo' \
  "${REPO_ROOT}/" "${REMOTE}:${DEPLOY_DIR}/"

echo -e "${GREEN}✓ Codebase synced successfully.${NC}"

# 4. Remote Environment Setup & Container Execution
echo -e "\n${YELLOW}⚙️ Starting containers and running migrations...${NC}"
ssh "${SSH_OPTS[@]}" "${REMOTE}" \
  "DEPLOY_HOST='${DEPLOY_HOST}' DEPLOY_USER='${DEPLOY_USER}' DEPLOY_DIR='${DEPLOY_DIR}' APP_DOMAIN='${APP_DOMAIN}' APP_WWW_DOMAIN='${APP_WWW_DOMAIN}' SKIP_MIGRATE='${SKIP_MIGRATE}' bash -s" <<'REMOTE_SCRIPT'
set -euo pipefail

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
    CORS_ORIGINS="http://${DEPLOY_HOST}"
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
${COMPOSE} -f docker-compose.prod.yml up -d --build --remove-orphans
${COMPOSE} -f docker-compose.prod.yml exec -T caddy caddy reload --config /etc/caddy/Caddyfile >/dev/null 2>&1 || ${COMPOSE} -f docker-compose.prod.yml restart caddy

if [[ "${SKIP_MIGRATE}" != "true" ]]; then
  echo ">> Running Alembic migrations..."
  ${COMPOSE} -f docker-compose.prod.yml exec -T backend alembic upgrade head
  CURRENT_LINE="$(${COMPOSE} -f docker-compose.prod.yml exec -T backend alembic current | tr -d '\r' | tail -n 1 || true)"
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
for i in $(seq 1 20); do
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
  echo "   cd ~/${DEPLOY_DIR} && ${COMPOSE} -f docker-compose.prod.yml exec backend python -m app.db.create_owner --name \"SPR Owner\" --phone \"9811000001\""
fi
REMOTE_SCRIPT

if [[ -n "${APP_DOMAIN}" ]]; then
  LIVE_URL="https://${APP_DOMAIN}"
  echo -e "\n${YELLOW}🔒 Verifying HTTPS & SSL certificate at ${LIVE_URL}/api/v1/health...${NC}"
  SSL_OK="false"
  for i in $(seq 1 15); do
    if curl -fsS --max-time 5 "${LIVE_URL}/api/v1/health" >/dev/null 2>&1; then
      SSL_OK="true"
      break
    fi
    sleep 3
  done

  if [[ "${SSL_OK}" == "true" ]]; then
    echo -e "${GREEN}✓ HTTPS & SSL certificate verified at ${LIVE_URL}${NC}"
    if [[ -n "${APP_WWW_DOMAIN}" ]]; then
      WWW_URL="https://${APP_WWW_DOMAIN}"
      WWW_OK="false"
      for i in $(seq 1 10); do
        if curl -fsSLI --max-time 5 "${WWW_URL}" >/dev/null 2>&1; then
          WWW_OK="true"
          break
        fi
        sleep 3
      done
      if [[ "${WWW_OK}" == "true" ]]; then
        echo -e "${GREEN}✓ Redirect & SSL verified for ${WWW_URL} -> ${LIVE_URL}${NC}"
      else
        echo -e "${YELLOW}⚠️ ${WWW_URL} not reachable yet—verify DNS for ${APP_WWW_DOMAIN} -> ${DEPLOY_HOST}.${NC}"
      fi
    fi
  else
    echo -e "${YELLOW}⚠️ HTTPS did not respond yet at ${LIVE_URL}. Recent spr_caddy logs:${NC}"
    ssh "${SSH_OPTS[@]}" "${REMOTE}" "cd '${DEPLOY_DIR}' && (sudo docker compose -f docker-compose.prod.yml logs --tail=25 caddy 2>/dev/null || sudo docker-compose -f docker-compose.prod.yml logs --tail=25 caddy)" || true
    echo -e "${YELLOW}Check that DNS (${APP_DOMAIN} -> ${DEPLOY_HOST}) and OCI Security List ports 80/443 (Source Port Range: All) are open.${NC}"
  fi
else
  LIVE_URL="http://${DEPLOY_HOST}"
fi

echo -e "\n${GREEN}======================================================================${NC}"
echo -e "${GREEN}  🎉 Deployment Complete!${NC}"
echo -e "${GREEN}======================================================================${NC}"
echo -e "👉 ${BLUE}Application URL:${NC}  ${LIVE_URL}"
echo -e "👉 ${BLUE}Health Endpoint:${NC}  ${LIVE_URL}/api/v1/health"
echo -e "${GREEN}======================================================================${NC}"

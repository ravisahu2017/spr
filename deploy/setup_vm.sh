#!/usr/bin/env bash
# ==============================================================================
# SPR Infra Homes ERP - OCI Ubuntu VM Bootstrap Script
# Idempotently checks and installs Docker, Compose v2, make, rsync, git,
# firewall rules, and 2G swap on the target Ubuntu VM.
#
# Usage (from your Mac using deploy/.env.deploy or flags):
#   ./deploy/setup_vm.sh
#   ./deploy/setup_vm.sh --host 92.4.87.249 --key ~/.ssh/oracle_cloud.key
#
# Or directly on the Ubuntu VM:
#   bash setup_vm.sh
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

run_ubuntu_setup() {
  set -euo pipefail
  export DEBIAN_FRONTEND=noninteractive

  TARGET_USER="${SUDO_USER:-$USER}"

  echo ">> [1/5] Checking required system packages..."
  REQUIRED_PKGS=(
    ca-certificates
    curl
    git
    gnupg
    jq
    lsb-release
    make
    openssl
    rsync
    unzip
    iptables-persistent
  )
  MISSING_PKGS=()
  for pkg in "${REQUIRED_PKGS[@]}"; do
    if ! dpkg -s "${pkg}" >/dev/null 2>&1; then
      MISSING_PKGS+=("${pkg}")
    fi
  done

  if [[ "${#MISSING_PKGS[@]}" -gt 0 ]]; then
    echo "   Installing missing packages: ${MISSING_PKGS[*]}"
    sudo apt-get update -qq
    sudo apt-get install -y -qq "${MISSING_PKGS[@]}"
  else
    echo "   ✓ All base packages already installed."
  fi

  echo ">> [2/5] Checking Docker Engine & Docker Compose v2..."
  if ! command -v docker >/dev/null 2>&1 || ! sudo docker compose version >/dev/null 2>&1; then
    echo "   Installing Docker Engine & Compose plugin..."
    curl -fsSL https://get.docker.com | sudo sh
  else
    echo "   ✓ Docker & Compose v2 already installed."
  fi

  if ! sudo systemctl is-active --quiet docker; then
    sudo systemctl enable --now docker
  fi
  if ! id -nG "${TARGET_USER}" | grep -qw docker; then
    sudo usermod -aG docker "${TARGET_USER}"
  fi

  echo ">> [3/5] Checking host firewall rules for HTTP (80) & HTTPS (443)..."
  IPTABLES_CHANGED="false"
  if command -v iptables >/dev/null 2>&1; then
    if ! sudo iptables -C INPUT -p tcp --dport 80 -j ACCEPT 2>/dev/null; then
      sudo iptables -I INPUT 1 -p tcp --dport 80 -j ACCEPT
      IPTABLES_CHANGED="true"
    fi
    if ! sudo iptables -C INPUT -p tcp --dport 443 -j ACCEPT 2>/dev/null; then
      sudo iptables -I INPUT 1 -p tcp --dport 443 -j ACCEPT
      IPTABLES_CHANGED="true"
    fi
    if [[ "${IPTABLES_CHANGED}" == "true" ]] && command -v netfilter-persistent >/dev/null 2>&1; then
      sudo netfilter-persistent save >/dev/null 2>&1 || true
    fi
  fi
  if command -v ufw >/dev/null 2>&1 && sudo ufw status | grep -q "Status: active"; then
    sudo ufw status | grep -qE '80/tcp\s+ALLOW' || sudo ufw allow 80/tcp >/dev/null
    sudo ufw status | grep -qE '443/tcp\s+ALLOW' || sudo ufw allow 443/tcp >/dev/null
  fi
  echo "   ✓ Firewall ports 80 & 443 verified."

  echo ">> [4/5] Checking swap..."
  if [[ -z "$(swapon --show --noheadings)" ]] && [[ ! -f /swapfile ]]; then
    AVAIL_KB="$(df --output=avail / | tail -n 1 | tr -d ' ')"
    if [[ "${AVAIL_KB}" -gt 10485760 ]]; then
      echo "   Creating 2G /swapfile..."
      sudo fallocate -l 2G /swapfile
      sudo chmod 600 /swapfile
      sudo mkswap /swapfile >/dev/null
      sudo swapon /swapfile
      if ! grep -q '^/swapfile ' /etc/fstab; then
        echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
      fi
    else
      echo "   Skipping swap creation (less than 10 GB free disk space)."
    fi
  else
    echo "   ✓ Swap already active."
  fi

  echo ">> [5/5] Ensuring app & backup directories exist..."
  mkdir -p "${HOME}/apps/spr-erp" "${HOME}/backups/spr-erp"
  echo "   ✓ VM requirements verified."
}

if [[ "$(uname -s)" == "Linux" ]] && [[ "${1:-}" != "--remote" ]]; then
  run_ubuntu_setup
  exit 0
fi

if [[ -f "${SCRIPT_DIR}/.env.deploy" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "${SCRIPT_DIR}/.env.deploy"
  set +a
fi

DEPLOY_HOST="${DEPLOY_HOST:-}"
DEPLOY_USER="${DEPLOY_USER:-ubuntu}"
DEPLOY_KEY="${DEPLOY_KEY:-}"
DEPLOY_PORT="${DEPLOY_PORT:-22}"

usage() {
  cat <<EOF
Usage: ./deploy/setup_vm.sh [options]

Checks and installs Docker, Compose v2, make, rsync, git, firewall rules, and swap on the Ubuntu VM.

Options:
  --host <ip_or_domain>   Remote VM IP or hostname (or set DEPLOY_HOST in deploy/.env.deploy)
  --user <ssh_user>       SSH user (default: ${DEPLOY_USER})
  --key  <path_to_key>    SSH private key path (or set DEPLOY_KEY in deploy/.env.deploy)
  --port <ssh_port>       SSH port (default: 22)
  -h, --help              Show this help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --host) DEPLOY_HOST="${2:-}"; shift 2 ;;
    --user) DEPLOY_USER="${2:-}"; shift 2 ;;
    --key)  DEPLOY_KEY="${2:-}"; shift 2 ;;
    --port) DEPLOY_PORT="${2:-}"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 1 ;;
  esac
done

if [[ -z "${DEPLOY_HOST}" ]]; then
  echo "Error: DEPLOY_HOST is required (--host or deploy/.env.deploy)." >&2
  usage
  exit 1
fi

if [[ -z "${DEPLOY_KEY}" ]]; then
  for candidate in \
    "${SCRIPT_DIR}/../../oracle_cloud.key" \
    "${SCRIPT_DIR}/../../../oracle_cloud.key" \
    "${HOME}/.ssh/oracle_cloud.key"; do
    if [[ -f "${candidate}" ]]; then
      DEPLOY_KEY="${candidate}"
      break
    fi
  done
fi

SSH_OPTS=(-p "${DEPLOY_PORT}" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10)
if [[ -n "${DEPLOY_KEY}" ]]; then
  DEPLOY_KEY="${DEPLOY_KEY/#\~/$HOME}"
  if [[ ! -f "${DEPLOY_KEY}" ]]; then
    echo "Error: SSH key not found at '${DEPLOY_KEY}'." >&2
    exit 1
  fi
  chmod 400 "${DEPLOY_KEY}"
  SSH_OPTS+=(-i "${DEPLOY_KEY}")
fi

echo "Checking/installing VM requirements on ${DEPLOY_USER}@${DEPLOY_HOST}..."
ssh "${SSH_OPTS[@]}" "${DEPLOY_USER}@${DEPLOY_HOST}" "bash -s" <<EOF
$(declare -f run_ubuntu_setup)
run_ubuntu_setup
EOF

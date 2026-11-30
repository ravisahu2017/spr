#!/usr/bin/env bash
set -euo pipefail

if docker compose version >/dev/null 2>&1; then
  COMPOSE_CMD="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE_CMD="docker-compose"
else
  echo "Error: Neither 'docker compose' nor 'docker-compose' is available." >&2
  exit 1
fi

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  echo "Creating .env from .env.example..."
  cp .env.example .env
fi

echo "Starting SPR Infra Homes ERP services..."
$COMPOSE_CMD up -d --build

echo "Waiting for backend container to accept Alembic migrations..."
for i in $(seq 1 20); do
  if $COMPOSE_CMD exec -T backend alembic upgrade head >/dev/null 2>&1; then
    echo "Database migrations are up to date."
    break
  fi
  if [ "$i" -eq 20 ]; then
    echo "Warning: Could not run migrations automatically; check 'make logs'." >&2
  fi
  sleep 2
done

echo ""
echo "SPR Infra Homes ERP is running:"
echo "  Frontend:   http://localhost:3000"
echo "  Backend:    http://localhost:8000"
echo "  API Docs:   http://localhost:8000/docs"
echo "  PostgreSQL: localhost:5432 (db: spr_infra_erp)"
echo ""
echo "Run 'make logs' to stream service logs or 'make down' to stop."

COMPOSE := $(shell if docker compose version >/dev/null 2>&1; then echo "docker compose"; else echo "docker-compose"; fi)

.PHONY: up dev down logs ps migrate seed test test-backend test-frontend clean

up:
	@if [ ! -f .env ] && [ -f .env.example ]; then cp .env.example .env; fi
	$(COMPOSE) up -d --build

dev:
	./dev.sh

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f

ps:
	$(COMPOSE) ps

migrate:
	$(COMPOSE) exec -T backend alembic upgrade head

seed:
	$(COMPOSE) exec -T backend python -m app.db.seed

test: test-backend test-frontend

test-backend:
	$(COMPOSE) exec -T backend pytest -v

test-frontend:
	$(COMPOSE) exec -T frontend npm run lint

clean:
	$(COMPOSE) down --remove-orphans

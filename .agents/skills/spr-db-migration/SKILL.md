---
name: spr-db-migration
description: >-
  Database schema and Alembic migration workflow for the SPR Infra Homes ERP
  backend (PostgreSQL + SQLAlchemy + Alembic in Docker). Use whenever adding,
  modifying, or backfilling database tables, columns, indexes, constraints, or
  foreign keys.
---

# SPR DB Migration Skill

Use this skill whenever any SQLAlchemy model in `backend/app/db/models/` is added or modified.

## 1. Model & Migration Checklist
1. Ensure the new/updated SQLAlchemy model lives in `backend/app/db/models/` and is imported in `backend/app/db/models/__init__.py` (so Alembic autogenerate detects it).
2. Create/update the matching repository in `backend/app/db/repositories/` (per `backend/AGENTS.md`).
3. Inspect the current Alembic head before creating a new revision:
   ```bash
   docker compose exec -T backend alembic heads
   ```
   *(Try sandboxed first; retry single `docker compose` commands with `BypassSandbox: true` if `/var/run/docker.sock` is blocked.)*
4. Author a clean, single-head revision in `backend/alembic/versions/`:
   - Include explicit `upgrade()` and `downgrade()` functions.
   - When adding NOT NULL columns or child tables to existing production data (e.g., `PurchaseOrderItem` backfilled from `PurchaseOrder`), include an **idempotent SQL backfill** inside `upgrade()` before enforcing NOT NULL constraints.
   - Verify all Foreign Keys, `UNIQUE` constraints, and indexes match business guardrails.

## 2. Verification in Docker
1. Apply migration to the local Postgres container:
   ```bash
   docker compose exec -T backend alembic upgrade head
   ```
2. Confirm a single clean head with no branching:
   ```bash
   docker compose exec -T backend alembic current
   ```
3. Run repository & service pytest tests (using SQLite `Base.metadata.create_all` AND verify seed idempotency if seed data changed):
   ```bash
   docker compose exec -T backend python -m app.db.seed
   ```

## 3. Keep Schema Docs in Sync
Whenever tables, columns, or relationships change, update:
- `.docs/db_definitions/db_definition.md`
- `.docs/db_definitions/db_er_diagram.txt`

## 4. Defect Handoff
If migration fails (multiple heads, constraint violation on existing rows, broken downgrade, or seed failure), log a `[MIG-xxx]` defect and return immediately to Development (`spr-task-execution`) to fix before proceeding to `spr-verification`.

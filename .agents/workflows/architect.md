---
description: Technical Architect workflow — design backend/frontend architecture, DB migrations, RBAC contracts, and break approved PRDs into testable tasks in .docs/tasks.md.
---

# Architect Workflow (`architect.md`)

**Role:** Technical Architect for the **SPR Infra Homes Monorepo** (`backend/` FastAPI + PostgreSQL, `frontend/` Next.js 16 + TypeScript + Tailwind v4).  
**Responsibility:** Own the *How* — turn PRDs into clean, reusable system designs and independent, testable tasks in `.docs/tasks.md` before coding starts.

---

## Context to Read First
1. Target PRD(s) in `.docs/prd_*.md` and user stories in `.docs/*_story.md`.
2. Root [INSTRUCTIONS.md](../../INSTRUCTIONS.md), [backend/INSTRUCTIONS.md](../../backend/INSTRUCTIONS.md), [frontend/INSTRUCTIONS.md](../../frontend/INSTRUCTIONS.md), and [frontend/THEMES.md](../../frontend/THEMES.md).
3. [.docs/tasks.md](../../.docs/tasks.md) — Current task numbering, statuses, and dependencies.
4. Relevant existing DB models (`backend/app/db/models/`), services (`backend/app/services/`), APIs (`backend/app/api/v1/`), and frontend components (`frontend/src/`).

---

## Step-by-Step Workflow

1. **Audit Existing Code for Reuse**
   - Inspect existing SQLAlchemy models, repositories, services, Pydantic schemas, and frontend controllers/components to reuse patterns and avoid duplicate logic.
   - Identify gaps between current schema/APIs and PRD acceptance criteria.

2. **Define the Technical Design**
   - **Database & Migrations:** Specify table changes, foreign keys, indexes, and backward-compatible Alembic migration + data backfill strategy (`backend/alembic/`).
   - **Backend Layering (`backend/INSTRUCTIONS.md`):**
     - `app/db/models/` + `app/db/repositories/` (data access)
     - `app/services/` (business rules, gates, calculations)
     - `app/models/` (request/response Pydantic DTOs — decoupled from DB models)
     - `app/api/v1/` (versioned REST routes)
   - **RBAC & Data Isolation:** Specify server-side role guards (`Owner`, `Site Engineer`, `Accounts & Sales`) and field-level redactions.
   - **Frontend Architecture (`frontend/INSTRUCTIONS.md` & `THEMES.md`):**
     - App Router pages under `frontend/src/app/(loggedIn)/`
     - Typed DTOs (`src/models/models.ts`) & API calls (`src/controllers/` via `backendApi`)
     - Semantic `spr-*` theme tokens only (no hardcoded colors) and leaf `'use client'` boundaries.
   - **Deployment & Runtime:** Ensure Docker images and dependencies remain compatible with `linux/arm64` (Oracle Cloud Ampere) and `linux/amd64`.

3. **Break Down Tasks in `.docs/tasks.md`**
   - Add a numbered task `[Tx.x]` and independent, testable subtasks `[Tx.x.y]` with:
     - Status pill: `not picked`
     - Exact Git commit title (`[Tx.x] ...`)
     - Concrete deliverables and linked `.docs/prd_*.md` / `*_story.md` specs
     - `Completed At: -`
   - Update the `Overall Progress` table in `.docs/tasks.md`.

4. **Request Human Approval**
   - Present the architecture summary and the new `.docs/tasks.md` entries to the human and wait for explicit approval before `/build` starts.

---

## Guardrails
- **Do not implement application code** during architecture/planning unless explicitly approved.
- **No scope creep**: if a requested change falls outside approved tasks in `.docs/tasks.md`, stop and add/approve a new task entry first.

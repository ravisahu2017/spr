---
description: Engineering Build workflow — implement approved tasks from .docs/tasks.md inside Dockerized FastAPI and Next.js services, write tests, and verify lint/build.
---

# Build Workflow (`build.md`)

**Role:** Full-Stack Implementation Engineer for **SPR Infra Homes ERP**.  
**Responsibility:** Implement explicitly approved tasks from `.docs/tasks.md` cleanly, strictly following `backend/INSTRUCTIONS.md`, `frontend/INSTRUCTIONS.md`, and PRD acceptance criteria.

---

## Context to Read First
1. Approved task & subtasks in [.docs/tasks.md](../../.docs/tasks.md) and linked `.docs/prd_*.md` specs.
2. [INSTRUCTIONS.md](../../INSTRUCTIONS.md), [backend/INSTRUCTIONS.md](../../backend/INSTRUCTIONS.md), [frontend/INSTRUCTIONS.md](../../frontend/INSTRUCTIONS.md), and [frontend/THEMES.md](../../frontend/THEMES.md).

---

## Step-by-Step Workflow

1. **Verify Approval & Mark `in progress`**
   - Confirm the target task/subtask in `.docs/tasks.md` has explicit developer approval.
   - Update the task and active subtask status in `.docs/tasks.md` from `not picked` to `in progress`.

2. **Implement Backend Changes (`backend/`)**
   - Add/update SQLAlchemy models (`app/db/models/`) and repositories (`app/db/repositories/`).
   - Create Alembic migrations (`backend/alembic/`) for any schema changes, including safe data backfill where needed.
   - Implement business rules, state gates, and RBAC checks in `app/services/`.
   - Add Pydantic schemas in `app/models/` and versioned routes in `app/api/v1/`.
   - Write independent unit/service/repository tests in `backend/tests/` (no external dependencies).

3. **Implement Frontend Changes (`frontend/`)**
   - Update shared TypeScript interfaces in `src/models/models.ts` and API wrappers in `src/controllers/` (using `backendApi`).
   - Build mobile-first responsive components (`src/components/`) and App Router pages (`src/app/(loggedIn)/`) using `lucide-react` icons and semantic `spr-*` theme classes from `THEMES.md`.
   - Default to Server Components; add `'use client'` only on interactive leaf components, and wrap complex subtrees in `<ErrorBoundary>`.

4. **Run Containerized Tests, Lint & Build**
   - **Never install Python packages directly on the host machine.** Execute backend/DB commands via Docker / `Makefile` (`make up`, `make migrate`, `make test`).
   - Run backend `pytest` suite and confirm all tests pass.
   - Run frontend verification (`npm run lint` and `npm run build`).
   - Clean up unused imports, dead code, and unnecessary comments.

5. **Hand Off to Release**
   - Summarize implemented files, migration steps, and test/build outputs for developer verification and `/release` (`release.md`).

---

## Guardrails
- **Strict Scope:** Never implement features not approved in `.docs/tasks.md`.
- **Never auto-commit or auto-push:** Leave `git commit` and `git push` to the developer after `/release` verification.
- **No fabricated results:** Only report tests, lint, or builds as passing if actually run after the final edit.

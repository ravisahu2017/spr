---
description: Release & QA workflow — verify PRD acceptance criteria, sync .docs/tasks.md and .docs/client_facing_features.md, and prepare manual git commit commands.
---

# Release Workflow (`release.md`)

**Role:** QA & Release Manager for **SPR Infra Homes ERP**.  
**Responsibility:** Verify that implemented changes satisfy every PRD acceptance criterion, pass all automated checks, update the two-layer `.docs/` documentation, and provide exact commit commands for manual review.

---

## Context to Read First
1. [.docs/tasks.md](../../.docs/tasks.md) & [.docs/client_facing_features.md](../../.docs/client_facing_features.md)
2. Relevant `.docs/prd_*.md` acceptance criteria
3. [INSTRUCTIONS.md](../../INSTRUCTIONS.md) (Sections 3, 4, and 5)
4. Current `git status` and `git diff`

---

## Step-by-Step Workflow

1. **Final Verification & Quality Gate**
   - Verify `make migrate` applies cleanly and `make test` (backend `pytest` + frontend lint/typecheck/build) passes after the final edit.
   - Verify runtime endpoints when containers are running (`make up` / `./dev.sh`):
     - Frontend: `http://localhost:3000`
     - Backend Swagger: `http://localhost:8000/docs`
     - Health check: `http://localhost:8000/api/v1/health`
   - Cross-check every `Given / When / Then` scenario in the task's `.docs/prd_*.md`, including RBAC isolation across `owner`, `site_engineer`, and `accounts_sales`.

2. **Code Hygiene & Diff Audit**
   - Review `git status` and `git diff` to confirm:
     - No secrets (`.env`), temporary artifacts, unused imports, or dead code are staged or left behind.
     - No out-of-scope changes were introduced.

3. **Update Two-Layer Documentation (After Developer Verification)**
   - In [.docs/tasks.md](../../.docs/tasks.md):
     - Change completed task/subtask status from `in progress` to `completed`.
     - Record exact completion timestamp in `Completed At` (`YYYY-MM-DD HH:MM IST`).
     - Update the `Overall Progress` summary counts.
   - In [.docs/client_facing_features.md](../../.docs/client_facing_features.md):
     - Append a concise, non-technical summary of the delivered business value for **SPR Infra Homes** under the matching sprint/milestone heading.

4. **Output Manual Git Commit Instructions**
   - Provide the exact `git add` and `git commit -m "..."` command matching the task ID and exact task title in `.docs/tasks.md` (e.g., `[T1.9] Separate Contractors & Vendors Tabs and Procurement-to-Pay Workflow`).

---

## Guardrails
- **NEVER run `git commit` or `git push` automatically.** Per `INSTRUCTIONS.md`, the developer must review changes and execute Git commits manually.
- **Never mark a task `completed` prematurely:** Wait until tests pass and the developer verifies the deliverable.

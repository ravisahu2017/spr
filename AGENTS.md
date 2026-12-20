# Instructions for AI Agents

## 1. Project Context & Execution Roadmap
- **Client & Domain:** This workspace contains the Real Estate ERP & Construction Management platform for **SPR Infra Homes** (a builder and developer in Ghaziabad, Uttar Pradesh).
- **Business Model:** SPR Infra Homes acquires plots, develops multi-story residential and commercial buildings (1, 2, 3, 4, and 5 BHK flats plus ground-floor commercial shops) across multiple concurrent projects, and sells developed units for profit.
- **Sequential Sprint Priority (STRICT):**
  1. **Sprint 1 — Construction & Procurement Management (BUILD FIRST):**
    - Multi-project & building/floor hierarchy setup.
    - Floor-wise construction milestone tracker with mobile site engineer progress logs, timestamped site photo uploads, and daily labor headcounts.
    - Material inventory & anti-pilferage control: Material Master, BOQ budgets (Estimated vs. Actual), and 3-step stock ledger (`PO -> Gate Photo GRN -> Daily Consumption`).
    - Contractor & vendor directory with milestone-linked payouts and payment ledgers.
    - Phase 1 Owner Dashboard (completion bars, spend vs. budget, live stock alerts, site photo feed).
  2. **Sprint 2 — Live Unit Inventory, Sales & Document Automation (BUILD SECOND):**
    - Visual color-coded floor-by-floor unit matrix (`Available`, `On Hold / Token` with auto-expiry, `Booked`, `Sold / Handed Over`).
    - Dynamic 1-click PDF Cost Sheet generator (Base Price, PLC, Parking, Maintenance, configurable GST) and Construction-Linked Payment (CLP) / Time-Linked schedules.
    - Automated Payment Demand Letters (triggered when Sprint 1 floor milestones hit 100%), Buyer Ledger, and numbered Payment Receipts (PDF).
    - Automated `.docx` & `.pdf` generation for 5 core templates: *Booking Form & Token Receipt (Bayana Patra)*, *Allotment Letter*, *Builder-Buyer Agreement (BBA)*, *Bank Home Loan NOC*, and *Possession Letter*.
  3. **Cross-Phase Core Features:**
    - Mobile OTP authentication (WhatsApp/SMS) and automated stakeholder notifications (owner stock/progress alerts, buyer demand letters/receipts).
    - Strict Role-Based Access Control (**Owner/Super Admin**, **Site Engineer**, **Accounts & Sales Team**) ensuring site engineers cannot view buyer pricing or owner profit margins.
- **Out-of-Scope (DO NOT BUILD):** Do not implement Aadhaar eSign integrations, Sub-Registrar (IGRSUP) portal automation, or stamp duty calculators.

## 2. Repository & Monorepo Architecture
- **Monorepo Structure:**
  - **`backend/`**: FastAPI service (Python, SQLAlchemy ORM, PostgreSQL, Pydantic), containerized with Docker.
  - **`frontend/`**: React web application (mobile-first responsive UI for site engineers and executive dashboards).
- **Service-Specific Guidelines:** Every repository/folder contains its own `AGENTS.md` file detailing local coding standards and conventions. **Always read and adhere to the local `AGENTS.md`** before making changes inside a specific directory.

## 3. Environment, Orchestration & Endpoints
- **Containerized Execution:** Both the backend service and PostgreSQL database run inside Docker containers. **Do not install Python dependencies directly on the host machine.** Keep Docker images compatible with `linux/arm64` (Oracle Cloud Ampere VM) and `linux/amd64`.
- **Service Orchestration:** Use the root `Makefile` commands (`make up`, `make dev`, `make down`, `make test`, `make logs`) or `./dev.sh` to start, manage, and test services together.
- **Exposed Full-Stack Endpoints:**
  - **Frontend:** `http://localhost:3000`
  - **Backend API:** `http://localhost:8000` (Interactive Swagger API docs at `http://localhost:8000/docs`)
  - **PostgreSQL:** `localhost:5432` (Database: `spr_infra_erp`)

## 4. Git & Version Control Workflow
- **Branch Consistency:** Use consistent Git branch names across service directories when working on shared features.
- **Commit Naming Alignment:** Every Git commit message must match the exact Task ID and Task Name defined in `tasks.md` (e.g., `[T1.1] Foundation, Auth (OTP) & Role-Based Access Control`).
- **Manual Review Before Push:** **Do not commit or push changes automatically.** Leave all `git commit` and `git push` actions for the user to execute after reviewing your changes, and remind the user of the exact `tasks.md` task title to use for the commit message.

## 5. Planning, `tasks.md` Management & Approval Protocol
- **Two-Layer Documentation Bridge:**
  - **`.docs/tasks.md` (Developer Layer — `.docs/` Directory):** Serves as the single source of truth between you (the agent) and the developer. Every technical task and subtask derived from the Sprint 1 -> Sprint 2 roadmap must be planned, approved, tracked, and timestamped here.
  - **`.docs/client_facing_features.md` (Client Layer — `.docs/` Directory):** Serves as the non-technical progress log shown to **SPR Infra Homes**. Whenever a task in `.docs/tasks.md` is marked complete, translate its business value into clear, non-technical language and append it to `.docs/client_facing_features.md`.
- **Initial Backlog & Task Creation (`.docs/tasks.md`):**
  - If `.docs/tasks.md` does not exist at the start of development, generate the full Sprint 1 -> Sprint 2 task and subtask breakdown in `.docs/tasks.md` first and get developer approval before writing application code.
  - Scope every task and subtask as an independent, deliverable, and testable unit of work with a unique ID (e.g., `[T1.1]`, `[T1.1.1]`), exact Git commit title, text status pill (`` `not picked` ``, `` `in progress` ``, `` `completed` ``), and completion timestamp field (`Completed At: -`).
- **Mandatory Approval & Closed-Loop SDLC Lifecycle (`.agents/skills/`):**
  1. **Approve Before Coding:** Present the target task and its subtasks from `.docs/tasks.md` to the developer for explicit approval **before** modifying code.
  2. **Mark In-Progress & Run `spr-task-execution`:** Once approved, update the task status in `.docs/tasks.md` from `` `not picked` `` to `` `in progress` `` and follow the closed-loop skill pipeline in `.agents/skills/spr-task-execution/SKILL.md`:
     - **`spr-db-migration` (`.agents/skills/spr-db-migration/SKILL.md`):** Run whenever DB models/schema change (Alembic revision + backfill + `alembic upgrade head` + `.docs/db_definitions/` sync).
     - **`spr-verification` (`.agents/skills/spr-verification/SKILL.md`):** Mandatory after every task. Audits `git diff`, writes/updates missing `backend/tests/` unit/API/RBAC tests, and executes Dockerized `pytest`, `npm run lint`, and `NODE_ENV=production npm run build`.
     - **`spr-code-review` (`.agents/skills/spr-code-review/SKILL.md`):** Mandatory after every task. Audits full `git diff` for PRD/story parity, Pydantic ↔ TypeScript DTO drift, 4-role RBAC & `site_engineer` redaction, notification channel policy, SSR hydration safety, and semantic `spr-*` theming.
     - **`spr-e2e-testing` (`.agents/skills/spr-e2e-testing/SKILL.md`):** Mandatory for any task with UI or user-facing API impact. Performs end-user browser QA (via the built-in `browser` subagent, zero code edits during the QA pass) on `http://localhost:3000` across Desktop (`1440×900`) and Mobile (`390×844`) viewports (`F5` persistence, form edge cases, loading/empty/error states, layout, RBAC direct URLs/Back/Forward/Logout, DevTools Console & Network errors, `[QA-TEST]` hygiene). *(May only be skipped for pure docs/CLI/infra tasks with zero UI impact — explicitly state why if skipped.)*
  3. **Closed-Loop Defect Feedback Rule (Zero Dropped Issues):** Whenever `spr-verification` (`[TEST-xxx]`), `spr-code-review` (`[REV-xxx]`), or `spr-e2e-testing` (`[BUG-xxx]`) raises ANY `FAIL` or `Critical`/`High`/`Medium` defect, you **MUST** automatically route those defects back into Development, fix them, and re-run every impacted gate (up to 3 fix-and-retest loops before escalating any unresolved blocker). Never stop at just reporting defects and never weaken test assertions.
  4. **Verify & Timestamp Completion:** Only **after** every required gate passes with `0` open Critical/High/Medium defects (confirmed by a **Closed-Loop SDLC Sign-Off Table**) and the developer verifies the results, mark the task/subtask `` `completed` `` in `.docs/tasks.md`, record the exact completion date and time (`YYYY-MM-DD HH:MM IST`), update `.docs/client_facing_features.md`, and output the exact matching `git commit -m "..."` command for the developer to run.
- **Scope Guardrail:** If the developer requests work outside the currently approved task in `tasks.md`, stop and prompt them to add and approve a new task entry in `tasks.md` before implementing it.
- **Code Hygiene:** Continuously remove unnecessary comments, unused imports, and dead code from the codebase.
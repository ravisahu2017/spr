---
name: spr-task-execution
description: >-
  Master closed-loop SDLC orchestrator for implementing tasks from
  `.docs/tasks.md` in the SPR Infra Homes ERP monorepo. Enforces approval,
  implementation, DB migration (`spr-db-migration`), automated verification
  (`spr-verification`), code review (`spr-code-review`), manual UI/E2E browser
  QA (`spr-e2e-testing`), and an automatic Fix -> Re-Test feedback loop so no
  defect raised by testing or review is ever dropped before completion.
---

# SPR Task Execution — Closed-Loop SDLC Orchestrator

Use this skill whenever implementing, fixing, or completing a task from `.docs/tasks.md`.

## Closed-Loop Execution Pipeline

```text
1. APPROVE  -->  2. IMPLEMENT  -->  3. DB MIGRATION (spr-db-migration)
                                            |
                                            v
7. SIGN-OFF <--  6. E2E UI QA  <--  5. CODE REVIEW  <--  4. VERIFICATION
(tasks.md)       (spr-e2e-testing)  (spr-code-review)    (spr-verification)
                       |                   |                     |
                       +-------------------+---------------------+
                                           |
                         Any FAIL or Critical/High/Medium defect?
                                           v
                                  AUTO-RETURN TO DEV (FIX)
                                           |
                                           v
                                RE-RUN AFFECTED QA GATES
                            (Loop up to 3x until ALL PASS)
```

---

## Stage 1 — Approval & Spec Alignment
1. Read the target task and subtasks in `.docs/tasks.md` plus matching specs in `.docs/prds/` and `.docs/user_stories/`.
2. Confirm explicit developer approval before modifying code.
3. Update the task status in `.docs/tasks.md` from `` `not picked` `` to `` `in progress` ``.

## Stage 2 — Implementation
1. Follow `backend/AGENTS.md` and `frontend/AGENTS.md` strictly.
2. Keep changes strictly scoped to the approved task.
3. Update relevant tests in `backend/tests/` and FAQ/seed data if the feature introduces or changes user-facing workflows.

## Stage 3 — Database Migration Gate (`spr-db-migration`)
- **When required:** Any change to `backend/app/db/models/` or database schema.
- Activate and follow `.agents/skills/spr-db-migration/SKILL.md`:
  - Generate/verify Alembic migration, backfill logic, and downgrade path.
  - Run `alembic upgrade head` inside Docker.
  - Sync `.docs/db_definitions/db_definition.md` and `.docs/db_definitions/db_er_diagram.txt`.
- If migration fails → return immediately to Stage 2, fix, and re-run Stage 3.

## Stage 4 — Automated Code & Test Verification Gate (`spr-verification`)
- Activate and follow `.agents/skills/spr-verification/SKILL.md`:
  - Audits `git diff` & RBAC/contract rules and writes missing `backend/tests/` unit/API/RBAC tests.
  - Runs targeted + full `pytest` inside Docker, `npm run lint`, and `NODE_ENV=production npm run build`.
  - Produces structured `[TEST-xxx]` findings if anything fails.

## Stage 5 — Adversarial Code Review Gate (`spr-code-review`)
- Activate and follow `.agents/skills/spr-code-review/SKILL.md`:
  - Reviews full `git diff` against PRD/story ACs, Pydantic ↔ TypeScript DTO parity, strict 4-role RBAC & `site_engineer` financial redaction, notification channel policy, SSR/hydration safety, and semantic `spr-*` theme compliance.
  - Produces structured `[REV-xxx]` findings.

## Stage 6 — Live Manual UI & E2E Browser QA Gate (`spr-e2e-testing`)
- Activate and follow `.agents/skills/spr-e2e-testing/SKILL.md`:
  - Drives the live app at `http://localhost:3000` via the built-in `browser` subagent (zero code edits during the QA pass) across Desktop (`1440×900`) and Mobile (`390×844`) viewports (`F5` persistence, form edge cases, loading/empty/error states, layout, RBAC direct URLs/Back/Forward/Logout, DevTools Console & Network errors, `[QA-TEST]` hygiene).
  - Produces structured `[BUG-xxx]` defects.
- *(Only skip for pure docs/CLI/infra tasks with zero UI impact, and record the explicit reason in the Sign-Off table.)*

---

## Mandatory Defect Feedback Loop (Zero Dropped Issues)

**HARD RULE:** Issues raised in Stages 4, 5, or 6 MUST NOT stop at a report. They MUST flow directly back into Development:

1. Collect every **`Critical`**, **`High`**, and **`Medium`** defect (`[TEST-xxx]`, `[REV-xxx]`, `[BUG-xxx]`) into an active **Fix Queue**.
2. **Do not ask whether to fix clear defects** — immediately fix every queued defect in `backend/` and/or `frontend/` and add a regression test in `backend/tests/` for each backend/logic bug.
3. **Re-run all impacted gates** after fixing:
   - Backend fix → re-run `spr-verification` + `spr-code-review` (+ `spr-e2e-testing` if UI-visible).
   - Frontend/UI fix → re-run `spr-verification` (`lint` + `NODE_ENV=production build`) + `spr-code-review` + `spr-e2e-testing`.
4. **Loop Exit Condition:**
   - **PASS:** All required gates report `PASS` with **`0` open Critical, High, or Medium defects**.
   - **Escalation (Max 3 Loops):** If a defect remains unresolved after 3 fix-and-retest iterations (or requires a product/architectural decision), stop, keep the task `in progress`, and present the exact failing defect IDs and root cause to the developer.
   - **Low-severity notes:** May be fixed right away or logged clearly in the Sign-Off table for developer sign-off.

---

## Stage 7 — Completion Sign-Off (Only After All Gates Pass)
1. Present the **Closed-Loop SDLC Sign-Off Table** to the developer:
   ```markdown
   ### Closed-Loop SDLC Sign-Off — `[Tx.x]`
   | Gate | Skill | Runs | Defects Raised → Fixed | Final Status |
   | :--- | :--- | :---: | :---: | :---: |
   | DB Migration | `spr-db-migration` | 1 | 0 → 0 | PASS / N/A |
   | Verification | `spr-verification` | 2 | 2 → 2 | PASS |
   | Code Review | `spr-code-review` | 1 | 1 → 1 | PASS |
   | Manual UI / E2E QA | `spr-e2e-testing` | 2 | 1 → 1 | PASS |
   ```
2. After developer confirmation, mark the task/subtask `` `completed` `` in `.docs/tasks.md` with timestamp (`YYYY-MM-DD HH:MM IST`), append the non-technical summary to `.docs/client_facing_features.md`, and provide the exact `git commit -m "..."` command (never auto-commit or push).

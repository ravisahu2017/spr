---
name: spr-verification
description: >-
  Automated code verification and test-authoring gate for the SPR Infra Homes
  ERP monorepo. Audits diffs and RBAC/contract rules, writes missing
  `backend/tests/` unit/API/RBAC tests, and executes Dockerized `pytest`,
  frontend `npm run lint`, and `NODE_ENV=production npm run build`. Returns
  numbered `[TEST-xxx]` defects that feed back into `spr-task-execution`.
---

# SPR Automated Verification Skill

Use this skill as **Stage 4** of `spr-task-execution` or whenever verifying backend/frontend builds, running tests, or closing test coverage gaps.

---

## 1. Scope & Diff Discovery
1. Run `git status -s` and `git diff --stat` to identify all changed files in `backend/` and `frontend/`.
2. Read the changed code and matching specs in `.docs/prds/`, `.docs/user_stories/`, and `.docs/tasks.md`.
3. Inspect existing tests in `backend/tests/` covering the modified modules.

---

## 2. Author Missing Automated Tests (`backend/tests/`)
When changed backend logic lacks coverage, write focused, deterministic tests in `backend/tests/test_<module>.py` matching repository conventions (`backend/AGENTS.md`):
- **Pure service unit tests:** `unittest.mock.MagicMock()` for DB/repositories.
- **Repository & transactional tests:** In-memory SQLite:
  ```python
  engine = create_engine(
      "sqlite://",
      connect_args={"check_same_thread": False},
      poolclass=StaticPool,
  )
  Base.metadata.create_all(engine)
  ```
- **HTTP & RBAC endpoint tests:** `fastapi.testclient.TestClient(app)` with `app.dependency_overrides[get_db]` and `app.dependency_overrides[get_current_user]` (always clean up overrides in `finally`).
- **Storage tests:** Use `local_storage` fixture from `backend/tests/conftest.py` (`tmp_path`).
- **Zero external dependencies:** Mock external WhatsApp/SMS/network calls; every test file must pass independently.
- **Required coverage:** Happy path + edge cases + negative guardrails (`400`/`403`/`404`/`409`/`422`) + **strict input validation** (10-digit Indian mobile `^[6-9]\d{9}$` rejecting oversized `20+` digit/short/non-Indian phones, Email, PAN, GSTIN, IFSC, Aadhaar Last-4, and whitespace-only required text across `test_validators.py` and schema tests) + 4-role RBAC isolation (`owner`, `project_owner`, `accounts_sales`, `site_engineer`, PO `unit_rate: null` redaction, `buyer` `user_whatsapp` rejection, session revocation on staff access changes).

---

## 3. Execute Verification Suite in Docker
**Never install Python packages or run `pytest` on the host.** Run each Docker command individually:

1. **Targeted backend pytest** (for changed modules):
   ```bash
   docker compose exec -T backend pytest -v tests/test_<module>.py
   ```
2. **Full backend pytest suite:**
   ```bash
   docker compose exec -T backend pytest -v
   ```
3. **Frontend ESLint:**
   ```bash
   docker compose exec -T frontend npm run lint
   ```
4. **Frontend TypeScript & Next.js production build** (`NODE_ENV=production` is required because the dev container sets `NODE_ENV=development`):
   ```bash
   docker compose exec -T -e NODE_ENV=production frontend npm run build
   ```

**Docker Sandbox Handling:**
- Try each `docker compose exec` command sandboxed first.
- If it fails with `dial unix /var/run/docker.sock: connect: operation not permitted`, retry **only that single `docker compose exec` command** with `BypassSandbox: true`.
- Never run destructive commands against `docker-compose.prod.yml`.

---

## 4. Strict Rules & Defect Handoff (`[TEST-xxx]`)
1. **No fake passes:** Every `PASS` must cite the exact command run and observed counts/exit code. If containers are stopped or a check could not run, mark it `BLOCKED`.
2. **Never weaken assertions:** If a test fails because of an application defect, keep the assertion strict and file a defect.
3. **Log every failure or uncovered bug as `[TEST-001]`:**
   ```markdown
   ### [TEST-001] Short descriptive title
   - **Severity:** Critical | High | Medium | Low
   - **Location:** `path/to/file:line`
   - **Command / Test:** Exact command or test case name
   - **Expected vs. Actual:** Clear root cause and observed output
   ```
4. **Closed-Loop Return to Development:**
   - **PASS:** Targeted & full `pytest`, `npm run lint`, and `NODE_ENV=production npm run build` all exit `0` with `0` Critical/High/Medium `[TEST-xxx]` defects.
   - **FAIL → Return to Development:** Route all `Critical`/`High`/`Medium` `[TEST-xxx]` defects directly into `spr-task-execution`'s Fix Queue, fix them in code, and re-run `spr-verification` until green before advancing.

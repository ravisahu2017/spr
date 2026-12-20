---
name: spr-code-review
description: >-
  Adversarial diff and architecture code review gate for the SPR Infra Homes
  ERP monorepo. Audits `git diff` against PRDs/user stories, Pydantic-to-TS DTO
  parity, strict 4-role RBAC & financial redaction, notification channel policy,
  SSR hydration safety, and semantic `spr-*` theming. Returns numbered
  `[REV-xxx]` defects that loop back into development before sign-off.
---

# SPR Code Review Skill

Use this skill as **Stage 5** of `spr-task-execution` or whenever reviewing changes before E2E QA and commit.

## 1. Inspect Full Diff & Specs
1. Run `git status -s` and `git diff` across `backend/` and `frontend/`.
2. Cross-check every modified requirement against its PRD in `.docs/prds/`, user story in `.docs/user_stories/`, and task entry in `.docs/tasks.md`.

## 2. Mandatory Review Checklist
Audit the diff strictly across all 6 dimensions:

1. **Cross-Stack API Contract Parity:**
   - Every request/response field in `backend/app/models/` matches `frontend/src/models/` and component payloads (including explicit `null` clearing via `model_fields_set`, optional fields, numeric types, and enum values).
2. **Strict 4-Role RBAC & Confidentiality:**
   - `site_engineer` blocked (`403`) on `/dashboard/owner`, `/contractors`, `/vendors`, `/units`, `/sales`, `/collections`, `/documents`, `/users`, `/masters`; PO `unit_rate` redacted (`null`); `/faq` has zero restricted links.
   - `project_owner` strictly scoped to `assigned_project_ids`.
   - `accounts_sales` blocked from Owner-only approvals, milestone verification, and Owner account mutations.
   - `buyer`-audience notifications strictly reject `user_whatsapp` (`400`).
   - User role/project/status/password changes revoke active `UserSession` records.
3. **Business Guardrails & Data Integrity:**
   - Uniqueness conflicts (`409`), 3-way match (`Invoiced Qty <= Verified GRN Qty`), flagged/pending GRN rejection, 100% verified milestone payout gate, overpayment prevention, fractional quantity support where domain units require decimals, demand idempotency, and zero-active-owner / self-lockout guards.
4. **Backend Architecture (`backend/AGENTS.md`):**
   - Business logic in `app/services/`, DB queries in `app/db/repositories/`, Pydantic DTOs in `app/models/`, thin routers in `app/api/v1/`.
5. **Frontend Quality, Form Layout & Theming (`frontend/AGENTS.md`):**
   - Semantic `spr-*` tokens (no raw hardcoded hex/Tailwind colors for primary surfaces/text).
   - `'use client'` boundaries respected; `Asia/Kolkata` timezone/locale formatting to prevent SSR hydration mismatches.
   - Accessible forms/modals (labels, in-modal error alerts, disabled submit buttons during flight, proper numeric input UX).
   - **Form & Grid Alignment Audit:** Flag any multi-column form row (`grid-cols-*`) that mixes `sr-only` / missing labels with visible `<label>` elements (causes stair-stepped inputs), mismatched `<select>` vs. `<input>` heights (`py-1.5` vs `py-2` or missing explicit height), or missing `items-end` alignment across sibling fields.
6. **Code Hygiene:**
   - No dead code, unused imports, debug logs, out-of-scope edits, or committed secrets.

## 3. Output & Feedback Loop to Dev
List every finding with severity and exact `file:line`:
```markdown
### [REV-001] Short title
- **Severity:** Critical | High | Medium | Low
- **Location:** `path/to/file:line`
- **Issue:** Clear explanation of the bug, contract mismatch, or RBAC risk.
- **Required Fix:** Concrete change needed.
```
- **FAIL → Return to Development:** Any `Critical`, `High`, or `Medium` `[REV-xxx]` finding MUST be added to `spr-task-execution`'s Fix Queue, fixed in code, and re-verified via `spr-verification` + `spr-code-review` before proceeding.

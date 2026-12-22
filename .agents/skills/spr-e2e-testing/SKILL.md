---
name: spr-e2e-testing
description: >-
  Live Manual UI and End-to-End Browser QA gate for the SPR Infra Homes ERP web
  app. Drives end-user browser testing via the built-in `browser` subagent
  across Desktop (1440x900) and Mobile (390x844) viewports with zero code edits
  during the QA pass, checking F5 persistence, form edge cases, DevTools
  Console/Network errors, and RBAC isolation, and returning `[BUG-xxx]` defects
  that feed back into `spr-task-execution` for fixing and re-verification.
---

# SPR E2E & Manual UI Testing Skill

Use this skill as **Stage 6** of `spr-task-execution` or whenever verifying live UI workflows, visual layout, or RBAC navigation in the browser.

---

## 1. Role & Strict QA-Pass Boundary
- **End-User Perspective:** Interact with the running application strictly through the live browser via the built-in `browser` subagent (`invoke_subagent` with `TypeName: "browser"`, `Model: "flash"`). Never probe pages with `curl` or backend scripts to bypass the UI.
- **No Code Edits During Testing:** Do **not** modify application source code while running the QA pass. Complete observation, capture evidence (screenshots, Console/Network errors), log every `[BUG-xxx]` defect, and only then hand the defect list back to Development (`spr-task-execution`).

---

## 2. Pre-Test Setup
1. **Read Target Specs:** Inspect the matching PRD (`.docs/prds/`), user story (`.docs/user_stories/`), and E2E workflow (`.docs/e2e_test_workflows.md`).
2. **Environment & Seed Accounts (`APP_ENV=development`):**
   - **URL:** `http://localhost:3000` (Staff Portal `/auth`, Public Landing `/`)
   - **Owner / Super Admin (`owner`):** `9999000001` / `owner123`
   - **Site Engineer (`site_engineer`):** `9999000002` / `engineer123`
   - **Accounts & Sales (`accounts_sales`):** `9999000003` / `sales123`
   - **Project Owner (`project_owner`):** Use or create a `[QA-TEST]` user via `/users` when testing project-scoped owner access.
3. **Mandatory Viewports (Test Both):**
   - **Desktop:** `1440×900` (or `1280×720`)
   - **Mobile:** `390×844` (check horizontal overflow, touch targets, responsive sidebar/navbars, and modals)
4. **DevTools Monitoring:** Instruct the `browser` subagent to capture **Console** errors/warnings and failed **Network** requests (`4xx`/`5xx`) throughout the session.

---

## 3. Core Testing Checklist (Every Page & Flow)
Verify all 7 areas in the browser pass:

1. **Happy Path:** Primary actions (create, read, update, delete, search, filter, sort, PDF/DOCX downloads) work end-to-end as intended.
2. **State & Persistence:** Refresh the page (`F5` / full reload) after **every** mutation to confirm data actually persisted to the backend and didn't just update local React state.
3. **Form Validation & Edge Cases:**
   - Submit empty or whitespace-only (`"   "`) required fields (`Name`, `Code`, `Address`, `Phone`).
   - **Phone Number Validation (Mandatory on Every Form with Phone Input):** Test `/auth`, `/users`, `/contractors`, `/vendors`, `/collections` (Buyer & Co-Applicant), `/inventory-sales` (Token Hold & Cost Sheet), and WhatsApp/SMS modal with:
     - Oversized strings (`923123112312312312313`, >10 digits) → input caps at 10 digits or rejects cleanly (never saved).
     - Short (`98102`), non-Indian prefix (`1234567890`, `5810200101`), or alphabetic strings (`98102abc01`) → blocked with a readable inline error before/at submission.
     - Valid `+91 98102-00101` or `09810200101` → normalizes cleanly to 10 digits (`9810200101`).
   - **Statutory / KYC / Financial ID Validation:** Whenever testing Contractors, Vendors, or Buyer KYC forms, also verify malformed **Email**, **PAN** (not `ABCDE1234F`), **GSTIN** (not 15-char), **Bank IFSC** (not `ABCD0123456`), and **Aadhaar Last-4** (not 4 digits) are rejected with readable inline messages.
   - Enter negative numbers, decimal/fractional quantities where supported, past dates, oversized strings, and special characters.
   - Double-click submit buttons rapidly to verify duplicate-submission protection.
4. **Loading, Empty & Error States:**
   - Spinners/skeletons appear during API calls and submit buttons disable while submitting.
   - Clean empty states when a list has `0` items (no broken tables or blank screens).
   - Errors render readable messages inside modals/alerts (never raw stack traces or `[object Object]`).
5. **Visual, Form Alignment & Layout Integrity (Mandatory Screenshot + Geometry Check):**
   - Open **every newly added or modified modal, drawer, and form** at both Desktop (`1440×900`) and Mobile (`390×844`) and capture a screenshot of each open state (never test only the main page).
   - Run an in-browser **DOM bounding-box geometry check** (`getBoundingClientRect()`) on every visible form/modal to catch cosmetic misalignment programmatically:
     - **Horizontal row alignment:** Sibling inputs/selects/buttons arranged side-by-side in the same grid row must share the same `top` offset (within `±2px`) and consistent control `height` (within `±4px`).
     - **Label symmetry:** Flag any horizontal grid row that mixes hidden (`sr-only`) and visible `<label>` elements (which causes stair-stepped inputs).
     - **No clipping or overflow:** Confirm `scrollWidth <= clientWidth` on the viewport and modal containers, no overlapping text, no clipped buttons, no broken images, and aligned table columns.
   - **Mandatory Visual Review by Orchestrator:** After the `browser` subagent finishes, inspect every captured screenshot directly with `read_file` to catch spacing, alignment, contrast, and visual-hierarchy defects that DOM assertions alone can miss. Any stair-stepped/misaligned form row must be logged as a `Medium` `[BUG-xxx]` defect so it routes back to Development.
6. **Role-Based Access Control (RBAC) & Navigation:**
   - Log in as each relevant role and confirm restricted pages, buttons, and sensitive data (such as PO unit rates or buyer pricing for `site_engineer`) are completely hidden or blocked — both via UI clicks **and** by pasting restricted URLs directly.
   - Verify browser **Back / Forward** buttons and **Logout** behavior (protected sessions cannot be accessed after logging out).
7. **Silent Technical Errors:**
   - Flag any **red JavaScript errors**, React hydration mismatches, or uncaught promise rejections in the Browser Console.
   - Flag any unexpected failed **Network requests** (`4xx` or `5xx`) during normal user actions.

---

## 4. Safety & Data Hygiene Rules
- Do **not** delete real or production records.
- Prefix all created test records clearly with **`[QA-TEST]`**.
- Never bypass authentication checks or run destructive database actions unless explicitly authorized for a disposable test environment.
- Verify every claimed browser outcome, visited origin, and screenshot against host-verified facts before reporting `PASS`.

---

## 5. Bug Reporting Format & Closed-Loop Handoff

Report session summary (URL, Roles Tested, Viewports Tested, Checklist Coverage, Verdict) and log every defect in this exact format:

```markdown
### [BUG-001] Short descriptive title
- **Severity:** Critical | High | Medium | Low
- **Screen / URL:** `/path/to/page`
- **Role & Viewport:** e.g., `SITE_ENGINEER` | Mobile (`390×844`)
- **Steps to Reproduce:**
  1. Navigate to...
  2. Enter...
  3. Click...
- **Expected Result:** What should have happened.
- **Actual Result:** What actually happened.
- **Evidence:** Console error, Network status code/response, or screenshot path.
```

### Pass / Fail Gate → Return to Development
- **PASS:** All target flows pass across Desktop & Mobile with `0` Console/Network errors and `0` Critical/High/Medium `[BUG-xxx]` defects.
- **FAIL → Return to Development:**
  - Route every `Critical`, `High`, and `Medium` `[BUG-xxx]` defect directly back into `spr-task-execution`'s Fix Queue.
  - After applying fixes, re-run `spr-verification` (`pytest`, `npm run lint`, `NODE_ENV=production npm run build`) AND re-run `spr-e2e-testing` on the affected screen(s) to confirm the fix visually and functionally before sign-off.

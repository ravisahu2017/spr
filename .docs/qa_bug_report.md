# Full-Site Visual, Cosmetic, Functional & RBAC QA Bug Report

- **Date Audited:** `2026-12-20 23:20 IST`
- **Environment:** `http://localhost:3000` (Frontend) · `http://localhost:8000` (Backend)
- **Roles Audited:**
  - `Owner / Super Admin` (`9999000001`)
  - `Site Engineer` (`9999000002`)
  - `Accounts & Sales` (`9999000003`)
- **Viewports Audited:** Desktop (`1440×900`) and Mobile (`390×844`)
- **Console / Network Health:** `0` JS/hydration console errors; `0` unexpected `4xx`/`5xx` HTTP responses (only expected `401` on invalid-password check and benign Next.js `_rsc` aborts on auth redirects)
- **Phase 1 Verdict:** `FAIL` (Functional workflows and RBAC isolation passed across all 14 routes; **14 visual, form alignment, mobile responsive, and accessibility defects** logged below for `[T5.5]` remediation)
- **Phase 2 Closed-Loop Remediation Verdict:** `PASS` (**All 14 defects (`[BUG-001]`–`[BUG-014]`) fixed, verified via `pytest` (115 passed), `npm run lint`, `NODE_ENV=production npm run build`, `git diff` review, and re-verified live in Browser QA across Desktop & Mobile — plus `min-w-0` flex containment added in `loggedInShell.tsx` to eliminate desktop table/grid clipping**)

---

## Summary Index

| Bug ID | Severity | Status | Route(s) | Viewport | Short Title |
| :--- | :---: | :---: | :--- | :---: | :--- |
| [`[BUG-001]`](#bug-001) | **High** | `Fixed & Re-Verified` | `/projects` | Desktop (`1440×900`) | Mixed-label stair-step misalignment (`21px`) in Create New Project form |
| [`[BUG-002]`](#bug-002) | **Medium** | `Fixed & Re-Verified` | `/dashboard` | Mobile (`390×844`) | Horizontal overflow (`+10px`) on Key Stock & Pending Bills section cards |
| [`[BUG-003]`](#bug-003) | **Medium** | `Fixed & Re-Verified` | `/inventory` | Desktop (`1440×900`) | Line-item row misalignment (`20–21px`) inside Raise Purchase Order modal |
| [`[BUG-004]`](#bug-004) | **Medium** | `Fixed & Re-Verified` | `/inventory` | Mobile (`390×844`) | 3-column squeeze wraps `Floor / Scope` select inside Log Usage modal |
| [`[BUG-005]`](#bug-005) | **Medium** | `Fixed & Re-Verified` | `/contractors`, `/vendors` | Mobile (`390×844`) | Multi-column modal grids truncate text & placeholders in Add/Edit modals |
| [`[BUG-006]`](#bug-006) | **Medium** | `Fixed & Re-Verified` | `/vendors` | Mobile (`390×844`) | Non-wrapping Supplier Directory card header crams vendor title into narrow column |
| [`[BUG-007]`](#bug-007) | **Medium** | `Fixed & Re-Verified` | `/inventory-sales` | Mobile (`390×844`) | Cost Sheet 3-col row misalignment (`17px`) & placeholder clipping |
| [`[BUG-008]`](#bug-008) | **Medium** | `Fixed & Re-Verified` | `/collections` | Mobile (`390×844`) | Record Payment & Buyer KYC 3-col modal grids wrap/truncate on 390px |
| [`[BUG-009]`](#bug-009) | **Medium** | `Fixed & Re-Verified` | Cross-App Modals | Both | Overlays lack `role="dialog"` / `aria-modal="true"` and explicit `<label htmlFor>` bindings |
| [`[BUG-010]`](#bug-010) | **Low** | `Fixed & Re-Verified` | `/vendors`, `/inventory-sales` | Both | Remaining `type="number"` fields show native browser spin buttons (`.no-spinner` missing) |
| [`[BUG-011]`](#bug-011) | **Low** | `Fixed & Re-Verified` | `/documents` | Both | Literal markdown backticks in Audit Register subtitle & mobile NOC/notes clipping |
| [`[BUG-012]`](#bug-012) | **Low** | `Fixed & Re-Verified` | `/notifications` | Desktop (`1440×900`) | Long Audit Log row wraps status badge & timestamp left below message body |
| [`[BUG-013]`](#bug-013) | **Low** | `Fixed & Re-Verified` | `/inventory-sales`, `/collections`, `/masters` | Desktop (`1440×900`) | Header action toolbars wrap to 2 lines & unit `502` status pills wrap |
| [`[BUG-014]`](#bug-014) | **Low** | `Fixed & Re-Verified` | `/projects`, `/construction` | Both | `+ Close Form` keeps `+` icon; Log Progress 5-field 2-col grid leaves `Plumbers` orphan |

---

## Detailed Defect Register

### <a id="bug-001"></a>`[BUG-001]` Mixed-label stair-step misalignment (`21px`) in Create New Project form
- **Severity:** High
- **Status:** `Open`
- **Screen / URL:** `/projects` (`Create New Project` collapsible form)
- **Role & Viewport:** `Owner` | Desktop (`1440×900`)
- **Steps to Reproduce:**
  1. Sign in as `Owner` and navigate to `/projects` at `1440×900`.
  2. Click `+ New Project` to expand `Create New Project`.
  3. Inspect Row 2 (`Plot address in Ghaziabad` alongside `Plot Area (sq.ft) *`) and Row 4 (`Target Completion` alongside `Brief configuration notes (optional)`).
- **Expected Result:** All sibling inputs/selects on the same horizontal grid row share uniform visible `<label>` headers, equal vertical `top` offsets (`±2px`), and equal control heights (`±4px`).
- **Actual Result:** Inputs without visible `<label>` tags stretch to `59px` tall (`top: 341px` / `482px`) while adjacent labeled inputs sit at `38px` tall (`top: 362px` / `503px`), creating `topDiff: 21px` and `heightDiff: 21px`.
- **Evidence:** [step_15_shot_3.png](file:///Users/ravisahu/.gemini/antigravity/brain/aba43e67-5a6a-4ceb-acca-3211d44c2d1c/browser_sandbox/screenshots/step_15_shot_3.png)

### <a id="bug-002"></a>`[BUG-002]` Mobile horizontal overflow (`+10px`) on Dashboard Key Stock & Pending Bills cards
- **Severity:** Medium
- **Status:** `Open`
- **Screen / URL:** `/dashboard`
- **Role & Viewport:** `Owner` | Mobile (`390×844`)
- **Steps to Reproduce:**
  1. Sign in as `Owner` and navigate to `/dashboard` at `390×844`.
  2. Scroll down to `Live On-Site Material Stock (Key Items)` and `Pending Contractor & Vendor Bills`.
- **Expected Result:** Every section card fits strictly within `390px` (`right <= 390px`).
- **Actual Result:** Both section containers extend horizontally from `x=16` to `right=400` (`+10px` beyond the `390px` viewport).
- **Evidence:** Pass A DOM bounding-box audit (`ELEMENT_OVERFLOW_VP`, `left: 16, right: 400, vpW: 390`).

### <a id="bug-003"></a>`[BUG-003]` Line-item row misalignment (`20–21px`) inside Raise Purchase Order modal
- **Severity:** Medium
- **Status:** `Open`
- **Screen / URL:** `/inventory` (`Raise Purchase Order` modal)
- **Role & Viewport:** `Owner` / `Accounts & Sales` | Desktop (`1440×900`)
- **Steps to Reproduce:**
  1. Navigate to `/inventory` at `1440×900` and click `Raise PO`.
  2. Click `+ Add Item` and inspect each line-item row (`Item #1`, `Item #2`).
- **Expected Result:** The `Material` dropdown and adjacent `Order Qty *` / `Unit Rate (₹)` fields share aligned labels and matching vertical `top` positions.
- **Actual Result:** The `Material` `<select>` has no visible `<label>` beside labeled `Order Qty *` and `Unit Rate (₹)` inputs, shifting it `20–21px` higher (`y=324` vs `y=345`).
- **Evidence:** [step_8_shot_2.png](file:///Users/ravisahu/.gemini/antigravity/brain/5345ccc3-da6f-4da1-a7ee-340525433df7/browser_sandbox/screenshots/step_8_shot_2.png)

### <a id="bug-004"></a>`[BUG-004]` 3-column squeeze wraps `Floor / Scope` select inside Log Daily Material Usage modal
- **Severity:** Medium
- **Status:** `Open`
- **Screen / URL:** `/inventory` (`Log Daily Material Usage` modal)
- **Role & Viewport:** `Owner` / `Site Engineer` | Mobile (`390×844`)
- **Steps to Reproduce:**
  1. Open `/inventory` at `390×844` and click `Log Usage`.
  2. Inspect the `Date * | Qty Used * | Floor / Scope` row.
- **Expected Result:** Controls stack cleanly (`grid-cols-1 sm:grid-cols-3`) or retain uniform single-line height on mobile.
- **Actual Result:** The 3-column grid squeezes `Floor / Scope` at `390px`, wrapping `Project-Wide` onto 2 lines (`height: 58px` vs `38px` for sibling Date/Qty inputs; `heightDiff: 20px`).
- **Evidence:** [step_14_shot_8.png](file:///Users/ravisahu/.gemini/antigravity/brain/5345ccc3-da6f-4da1-a7ee-340525433df7/browser_sandbox/screenshots/step_14_shot_8.png)

### <a id="bug-005"></a>`[BUG-005]` Multi-column modal grids truncate text & placeholders in Contractor & Vendor modals
- **Severity:** Medium
- **Status:** `Open`
- **Screen / URL:** `/contractors` (`Add/Edit Contractor`) and `/vendors` (`Add/Edit Material Supplier`)
- **Role & Viewport:** `Owner` / `Accounts & Sales` | Mobile (`390×844`)
- **Steps to Reproduce:**
  1. Open `/contractors` and `/vendors` at `390×844`.
  2. Open `Add Contractor` / `Edit Contractor` and `Add Supplier` / `Edit Supplier`.
- **Expected Result:** Form grids collapse cleanly (`grid-cols-1 sm:grid-cols-2` / `sm:grid-cols-3`) so inputs and placeholders are never clipped on `390px` screens.
- **Actual Result:** 2- and 3-column rows (`Contact Person | PAN | GSTIN`, `Bank Name | Account # | IFSC`, `Categories | Email`) remain multi-column on mobile, truncating placeholders/values (`Contact Pers`, `Axis Bank, N`, `UTIB000071`, `Supplied Categories (e`).
- **Evidence:** [step_46_shot_2.png](file:///Users/ravisahu/.gemini/antigravity/brain/5345ccc3-da6f-4da1-a7ee-340525433df7/browser_sandbox/screenshots/step_46_shot_2.png), [step_77_shot_1.png](file:///Users/ravisahu/.gemini/antigravity/brain/5345ccc3-da6f-4da1-a7ee-340525433df7/browser_sandbox/screenshots/step_77_shot_1.png)

### <a id="bug-006"></a>`[BUG-006]` Non-wrapping Supplier Directory card header crams vendor title on Mobile
- **Severity:** Medium
- **Status:** `Open`
- **Screen / URL:** `/vendors` → `Supplier Directory` tab
- **Role & Viewport:** `Owner` / `Accounts & Sales` | Mobile (`390×844`)
- **Steps to Reproduce:**
  1. Navigate to `/vendors` at `390×844`.
  2. Click the `Supplier Directory` tab and inspect the supplier cards.
- **Expected Result:** Supplier name/badges stack cleanly above or wrap gracefully with the phone & `Edit` / `Deactivate` action buttons (`flex-col sm:flex-row`).
- **Actual Result:** The non-wrapping horizontal header row forces the supplier title (`Added Via SPR Imperial`) and metadata into a ~70px column wrapping word-by-word across 4+ lines.
- **Evidence:** [step_73_shot_4.png](file:///Users/ravisahu/.gemini/antigravity/brain/5345ccc3-da6f-4da1-a7ee-340525433df7/browser_sandbox/screenshots/step_73_shot_4.png)

### <a id="bug-007"></a>`[BUG-007]` Cost Sheet 3-col row misalignment (`17px`) & placeholder clipping on Mobile
- **Severity:** Medium
- **Status:** `Open`
- **Screen / URL:** `/inventory-sales` → Unit drawer → `Cost Sheet & Payment Plan`
- **Role & Viewport:** `Owner` / `Accounts & Sales` | Mobile (`390×844`)
- **Steps to Reproduce:**
  1. Open `/inventory-sales` at `390×844`, tap an available unit (`Unit 503`), and switch to `Cost Sheet & Payment Plan`.
- **Expected Result:** Form fields align cleanly without wrapped labels or clipped placeholders on mobile.
- **Actual Result:** `Maintenance Dep. (₹)` label wraps onto 2 lines inside the 3-column grid, pushing its input box down `17px` (`top=423` vs `406/407`), and `Prospect / Buyer Name` & `Special quote remarks` truncate.
- **Evidence:** [step_26_shot_4_inv-sales-cost-sheet-mobile.png](file:///Users/ravisahu/.gemini/antigravity/brain/62696e60-ad89-4342-acd4-8ba4070663d8/browser_sandbox/screenshots/step_26_shot_4_inv-sales-cost-sheet-mobile.png)

### <a id="bug-008"></a>`[BUG-008]` Record Payment & Buyer KYC 3-col modal grids wrap/truncate on Mobile
- **Severity:** Medium
- **Status:** `Open`
- **Screen / URL:** `/collections` (`Record Split-Mode Buyer Payment` and `Buyer & Co-Applicant KYC` modals)
- **Role & Viewport:** `Owner` / `Accounts & Sales` | Mobile (`390×844`)
- **Steps to Reproduce:**
  1. Open `/collections` at `390×844`.
  2. Open `Buyer KYC` and `+ Record Payment` modals.
- **Expected Result:** Multi-field rows collapse cleanly on mobile so dropdown labels don't wrap and placeholders don't clip.
- **Actual Result:** In `Record Payment`, the 3-column payment row wraps `NEFT / RTGS` onto 2 lines (taller than siblings) and clips `Cheque # / UTR` to `Cheque # / U`. In `Buyer KYC`, 3-column rows clip `Aadhaar Last 4`, `Co-Applicant Name`, and `Co-App Phone`.
- **Evidence:** [step_47_shot_5.png](file:///Users/ravisahu/.gemini/antigravity/brain/62696e60-ad89-4342-acd4-8ba4070663d8/browser_sandbox/screenshots/step_47_shot_5_collections-buyer-kyc-modal-mobile.png), [step_47_shot_6.png](file:///Users/ravisahu/.gemini/antigravity/brain/62696e60-ad89-4342-acd4-8ba4070663d8/browser_sandbox/screenshots/step_47_shot_6_collections-record-payment-modal-mobile.png)

### <a id="bug-009"></a>`[BUG-009]` Modals lack `role="dialog"` / `aria-modal="true"` and explicit `<label htmlFor>` bindings
- **Severity:** Medium
- **Status:** `Open`
- **Screen / URL:** `/construction`, `/inventory`, `/contractors`, `/vendors`, `/inventory-sales`, `/collections`, `/documents`, `/notifications`, `/masters`, `/users`, `/faq`
- **Role & Viewport:** All roles | Desktop & Mobile
- **Steps to Reproduce:**
  1. Open any modal overlay (e.g., `Log Progress` on `/construction`, `Raise PO` on `/inventory`, `Edit Access` on `/users`).
  2. Inspect DOM attributes on the modal container and `<label>` elements.
- **Expected Result:** Modal containers declare `role="dialog"` and `aria-modal="true"`, and labels associate programmatically (`htmlFor` / wrapping control) for screen readers and keyboard accessibility.
- **Actual Result:** Modal wrappers render as generic `div.fixed.inset-0` without `role="dialog"` / `aria-modal="true"`, and several inputs (e.g., `/construction` Log Progress inputs) lack programmatic label association.
- **Evidence:** Pass A & Pass B DOM audits (`hasDialogRole: false`).

### <a id="bug-010"></a>`[BUG-010]` Remaining `type="number"` inputs show browser spin buttons (`.no-spinner` missing)
- **Severity:** Low
- **Status:** `Open`
- **Screen / URL:** `/vendors` (`Add/Edit Supplier` `Credit Terms (Days)`) and `/inventory-sales` (`PaymentPlanTemplatesModal` `%` stage inputs, `UnitSalesMatrixClient` area/batch inputs)
- **Role & Viewport:** `Owner` / `Accounts & Sales` | Desktop & Mobile
- **Steps to Reproduce:**
  1. Open `Edit Supplier` on `/vendors` or `Payment Plans` on `/inventory-sales`.
  2. Inspect numeric fields.
- **Expected Result:** Percentage and credit-term/numeric fields consistently suppress unwanted browser spin arrows (`no-spinner` + wheel guard) where steppers aren't intended.
- **Actual Result:** `Credit Terms (Days)` in `VendorsManagerClient.tsx` and `%` stage / unit area/batch inputs in `PaymentPlanTemplatesModal.tsx` & `UnitSalesMatrixClient.tsx` still render browser `▲▼` spinners.
- **Evidence:** [step_77_shot_1.png](file:///Users/ravisahu/.gemini/antigravity/brain/5345ccc3-da6f-4da1-a7ee-340525433df7/browser_sandbox/screenshots/step_77_shot_1.png)

### <a id="bug-011"></a>`[BUG-011]` Literal markdown backticks in Documents Audit Register subtitle & mobile NOC clipping
- **Severity:** Low
- **Status:** `Open`
- **Screen / URL:** `/documents` (`LegalDocumentsClient.tsx`)
- **Role & Viewport:** `Owner` / `Accounts & Sales` | Desktop & Mobile
- **Steps to Reproduce:**
  1. Navigate to `/documents` and inspect the `Generated Document Audit Register` subtitle.
  2. On Mobile (`390×844`), click `+ Generate Legal Document` and select `Bank Home Loan NOC`.
- **Expected Result:** Clean plain text (e.g., `.docx and .pdf`) without literal backticks, and full-width stacked NOC fields on mobile.
- **Actual Result:** Subtitle displays literal backticks: ``Every generated `.docx` and `.pdf` is archived...``. On `390px` mobile, `Loan App / Sanction Ref #` and notes placeholder truncate.
- **Evidence:** [step_53_shot_1_documents-register-desktop.png](file:///Users/ravisahu/.gemini/antigravity/brain/62696e60-ad89-4342-acd4-8ba4070663d8/browser_sandbox/screenshots/step_53_shot_1_documents-register-desktop.png)

### <a id="bug-012"></a>`[BUG-012]` Long Notification Audit Log row wraps status badge & timestamp left beneath message body
- **Severity:** Low
- **Status:** `Open`
- **Screen / URL:** `/notifications` (`NotificationsHubClient.tsx`)
- **Role & Viewport:** `Owner` / `Accounts & Sales` | Desktop (`1440×900`)
- **Steps to Reproduce:**
  1. Navigate to `/notifications` at `1440×900` and inspect the Delivery Audit Log cards (e.g. `QA Auto Notify Test` row).
- **Expected Result:** Left message content truncates/wraps within `min-w-0 flex-1` while the right-hand `Sent` pill + timestamp stays pinned right (`shrink-0`).
- **Actual Result:** Wide message text forces the status pill & timestamp onto a second line on the left side under the message body.
- **Evidence:** [step_8_shot_1.png](file:///Users/ravisahu/.gemini/antigravity/brain/267ea120-1ba2-4c55-9523-b20ab1262063/browser_sandbox/screenshots/step_8_shot_1.png), [step_46_shot_5.png](file:///Users/ravisahu/.gemini/antigravity/brain/267ea120-1ba2-4c55-9523-b20ab1262063/browser_sandbox/screenshots/step_46_shot_5.png)

### <a id="bug-013"></a>`[BUG-013]` Desktop header toolbars & unit card status pills wrap at `1440×900`
- **Severity:** Low
- **Status:** `Open`
- **Screen / URL:** `/inventory-sales`, `/collections`, `/masters`
- **Role & Viewport:** `Owner` / `Accounts & Sales` | Desktop (`1440×900`)
- **Steps to Reproduce:**
  1. Navigate to `/inventory-sales`, `/collections`, and `/masters` (`Construction Stages` tab) at `1440×900`.
- **Expected Result:** Header action buttons align on a single balanced toolbar row (`shrink-0 whitespace-nowrap`) and unit card `3 BHK` / `Sold / Handed Over` badges stay single-line.
- **Actual Result:** `+ Add Unit` (`/inventory-sales`), `+ Record Payment` (`/collections`), and `+ Add New` (`/masters` Construction Stages) wrap onto a 2nd row; unit `502` wraps `3 BHK` and `Sold / Handed Over` onto 2 lines.
- **Evidence:** [step_4_shot_1_inventory-sales-desktop.png](file:///Users/ravisahu/.gemini/antigravity/brain/62696e60-ad89-4342-acd4-8ba4070663d8/browser_sandbox/screenshots/step_4_shot_1_inventory-sales-desktop.png), [step_20_shot_4.png](file:///Users/ravisahu/.gemini/antigravity/brain/267ea120-1ba2-4c55-9523-b20ab1262063/browser_sandbox/screenshots/step_20_shot_4.png)

### <a id="bug-014"></a>`[BUG-014]` `+ Close Form` button keeps `+` icon & Log Progress 5-field grid leaves orphan box
- **Severity:** Low
- **Status:** `Open`
- **Screen / URL:** `/projects` (`+ New Project` toggle) and `/construction` (`Log Progress` modal)
- **Role & Viewport:** `Owner` / `Site Engineer` | Desktop & Mobile
- **Steps to Reproduce:**
  1. On `/projects`, click `+ New Project` and check the toggle button icon (`+ Close Form`).
  2. On `/construction`, click `Log` on any stage and inspect the 5-field grid (`Log Date`, `Masons`, `Helpers`, `Electricians`, `Plumbers`).
- **Expected Result:** Expanded toggle uses a close/minus icon (`Close Form` without `+`), and `Log Progress` places `Log Date` cleanly above the 2×2 labor headcount grid (eliminating the half-width orphan `Plumbers` box).
- **Actual Result:** Toggle renders `+ Close Form` and `Plumbers` renders alone as a half-width cell on row 3.
- **Evidence:** [step_15_shot_3.png](file:///Users/ravisahu/.gemini/antigravity/brain/aba43e67-5a6a-4ceb-acca-3211d44c2d1c/browser_sandbox/screenshots/step_15_shot_3.png), [step_34_shot_2.png](file:///Users/ravisahu/.gemini/antigravity/brain/aba43e67-5a6a-4ceb-acca-3211d44c2d1c/browser_sandbox/screenshots/step_34_shot_2.png)

---

## Informational Note (Dev Seed / Local Test Data)
- **`[INFO-001]` Pre-existing Test Uploads on `/dashboard`:** Under `Recent Site Photo Feed Across Projects`, `SPR_D380` (`Excavation site update`) shows a WooCommerce 404 screenshot and `SPR-IH` (`abcd`) entries show garment photos from prior manual local upload tests. (Application photo rendering and lightbox behavior are healthy.)

# Missing FAQ Coverage & Content Gaps (`.docs/missing_in_faq.md`)

**Verified On:** `2026-12-16 08:36 IST`  
**Scope Audited:** Sprint 1 (`[T1.1]`–`[T1.7]`, `[T1.9]`) & Sprint 2 (`[T2.1]`–`[T2.5]`) against [`backend/app/db/faq_seed_data.py`](../backend/app/db/faq_seed_data.py), live PostgreSQL `faq_items` (26 seeded rows), and `/faq` UI across `Owner`, `Site Engineer`, and `Accounts & Sales`.

> **Root Cause:** `[T2.5]` (FAQ Center) was completed on `2026-12-16 07:46 IST` before `[T2.2]` (`08:04 IST`), `[T2.3]` (`08:14 IST`), and `[T2.4]` (`08:23 IST`), leaving those Sprint 2 workflows without seeded FAQ guides.

---

## 1. Missing Sections & Workflows in `DEFAULT_FAQ_ITEMS`

### A. `Buyer Collections` (`module = "collections"`, `/collections`) — **0 FAQs**
The `Buyer Collections` filter chip does not appear on `/faq` for `owner` or `accounts_sales` (search for `"demand letter"` returns `No matching guides found`).

**Missing Guides (`target_roles`: `["owner", "accounts_sales"]`, `action_route`: `"/collections"`):**
1. **Buyer KYC Onboarding:** How to record/update Buyer & Co-Applicant KYC (PAN, Aadhaar, email, address) for a booked unit.
2. **Automated / Milestone-Triggered Demand Letters:** How completing a Sprint 1 floor milestone to `100%` flags Construction-Linked (CLP) buyers, how to sync/issue Demand Letters, and how to download Demand Letter PDFs.
3. **Split-Mode Payment Collection & Overdue Tracking:** How to record partial/full buyer payments (`NEFT/RTGS`, `Cheque`, `UPI`, `Cash`) against a unit or demand letter, check overdue balances, and handle excess-payment cap overrides.
4. **Numbered Payment Receipts:** How sequential receipt numbers are generated and how to download a Payment Receipt PDF.

---

### B. `Legal Documents` (`module = "documents"`, `/documents`) — **0 FAQs**
The `Legal Documents` filter chip does not appear on `/faq` for `owner` or `accounts_sales` (search for `"legal"` returns `No matching guides found`).

**Missing Guides (`target_roles`: `["owner", "accounts_sales"]`, `action_route`: `"/documents"`):**
1. **Generating the 5 Core Legal Templates (`.docx` & `.pdf`):** How to auto-populate and generate *Bayana Patra*, *Allotment Letter*, *Builder-Buyer Agreement (BBA)*, *Bank Home Loan NOC*, and *Possession Letter* from Buyer KYC, Unit, Cost Sheet, and Payment records.
2. **Pre-Generation Prerequisites & Overrides:** What KYC / booking / balance prerequisites apply (e.g., Possession Letter balance checks and Owner override).
3. **Document Generation History:** Where to view previously generated documents and re-download `.docx` or `.pdf` files.

---

### C. `Unit Sales Matrix` — Cost Sheet & Payment Plans (`[T2.2]`, `module = "unit_sales"`, `/inventory-sales`) — **0 FAQs**
The `unit_sales` module currently has 5 FAQs covering Token Holds, Hold-to-Booking / Sold transitions, Hold Expiry, Batch Floor unit creation, and Owner Booking Cancellation, but **none** for `[T2.2]` (search for `"cost sheet"` returns `No matching guides found`).

**Missing Guides (`target_roles`: `["owner", "accounts_sales"]`, `action_route`: `"/inventory-sales"`):**
1. **1-Click Cost Sheet Builder & PDF Download:** How to configure Base Price, negotiated rate/discount, PLC, Parking, Maintenance Deposit, and GST %, preview Total Payable, and download a branded Cost Sheet PDF.
2. **Payment Plan Templates & Unit Assignment (CLP & Time-Linked):** How to create/manage Payment Plan Templates and assign a Construction-Linked Plan (tied to Sprint 1 `ProjectMilestone` stages) or Time-Linked Plan to a unit.

---

### D. `Construction Logs` (`module = "construction"`, `/construction`) — **Missing `accounts_sales` Read-Only Guide**
`Accounts & Sales` users have `Construction Logs` in their sidebar, yet all 3 `construction` FAQs target `["owner", "site_engineer"]` only (so `Construction Logs` shows **0 FAQs** for `accounts_sales`).

**Missing Guide (`target_roles`: `["accounts_sales"]`, `action_route`: `"/construction"`):**
1. **Inspecting Milestone Progress (Read-Only):** How Accounts & Sales staff verify floor milestone completion & Owner verification status before drafting contractor milestone bills or issuing buyer demand letters.

---

### E. `Overview` / Owner Dashboard (`/dashboard`) — **0 Dashboard-Specific FAQs**
There are no guides explaining the Owner Dashboard KPIs (progress bars, Spend vs. Budget, live stock alerts, pending bills queue, and site photo lightbox) or non-Owner quick-action dashboards.

---

## 2. Stale / Mismatched Instructions in Existing Seeded FAQs

Several existing FAQs in [`backend/app/db/faq_seed_data.py`](../backend/app/db/faq_seed_data.py) reference button/tab labels or UI controls that do not match the live UI:

| FAQ Question | Current FAQ Text | Actual Live UI |
| :--- | :--- | :--- |
| `How do I add a new staff member and assign a role?` | `"Click Add Staff."` / `"Assign projects for Site Engineers, then save."` | Inline `"Add Staff Member"` form with `"+ Add"` button (`UsersDirectoryClient.tsx`); **no project assignment selector** in the UI. |
| `How do I deactivate a staff member who has left?` | `"Find the staff member and edit their account. Switch the account to Inactive and save."` | Direct `"Deactivate"` button in the Staff Directory table row (no edit modal). |
| `How do I verify or flag a Gate GRN?` | `"Open GRNs marked Pending Verification."` / `"Mark Verified, or Flagged with a note..."` | Tab is `"Gate GRNs"`, badge is `"Pending Verify"`, buttons are `"Verify"` and `"Flag"` (no note prompt on Flag). |
| `How do I raise a Purchase Order for materials?` | `"Go to Purchase Orders and create a new PO."` | Button is `"Raise PO"` (submit `"Issue Purchase Order"`). |
| `How do I record a payment to a contractor?` | `"Open Contractors and go to Bills."` / `"choose Record Payment."` | Tab is `"Work Orders & Bills"`, button is `"Record Payout"`. |
| `How do I add a material supplier?` | `"Open Vendors and go to the Directory tab."` | Tab is `"Supplier Directory"`. |
| `How do I record a vendor invoice against verified GRNs?` | `"Open Vendors and go to Bills."` / `"Create a bill..."` | Tab is `"Vendor Bills (3-Way Match)"`, button is `"Log Vendor Invoice / Advance"`. |

---

## 3. Summary Coverage Count (Live DB as of `2026-12-16`)

- **Owner (`owner`):** 26 FAQs (`Account & Help`: 3, `Projects`: 2, `Construction Logs`: 3, `Material & GRN`: 5, `Contractors`: 3, `Vendors`: 3, `Unit Sales Matrix`: 5, `Staff & RBAC`: 2, **`Buyer Collections`: 0**, **`Legal Documents`: 0**)
- **Accounts & Sales (`accounts_sales`):** 16 FAQs (`Account & Help`: 2, `Projects`: 1, `Material & GRN`: 3, `Contractors`: 3, `Vendors`: 3, `Unit Sales Matrix`: 4, **`Construction Logs`: 0**, **`Buyer Collections`: 0**, **`Legal Documents`: 0**)
- **Site Engineer (`site_engineer`):** 7 FAQs (`Account & Help`: 2, `Projects`: 1, `Construction Logs`: 2, `Material & GRN`: 2; all restricted routes and financial/sales FAQs properly excluded)

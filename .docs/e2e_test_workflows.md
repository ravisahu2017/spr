# End-to-End Test Workflows — Plot Setup to Legal Document Generation (`.docs/e2e_test_workflows.md`)

Reproducible end-to-end QA workflows covering the full **SPR Infra Homes ERP** lifecycle (Sprint 1 + Sprint 1.1 + Sprint 2) across **UI (`http://localhost:3000`)** and **API (`http://localhost:8000/api/v1`)**.

### Development Seed Accounts (`APP_ENV=development`)
| Role | Mobile | Password |
| :--- | :--- | :--- |
| **Owner / Super Admin** | `9999000001` | `owner123` |
| **Site Engineer** | `9999000002` | `engineer123` |
| **Accounts & Sales** | `9999000003` | `sales123` |

> **Pre-flight:** Ensure containers are up and seeded (`./dev.sh` or `make up && make migrate && make seed`).

---

## Workflow 1: Full Revenue Lifecycle (Project → Unit Hold → Cost Sheet → CLP → Milestone → Demand Letter → Payment Receipt → All 5 Legal Docs)

**Goal:** Prove end-to-end integration from Sprint 1 construction milestones all the way through Sprint 2 sales, collections, and `.docx`/`.pdf` legal document generation.

### Stage A — Project & Unit Setup (`Owner` / `Accounts & Sales`)
1. Sign in as **Owner** (`9999000001`) at `/auth`.
2. Open **Projects** (`/projects`) → select `SPR Imperial Heights` (`SPR-IH`) (or create a new test project with auto-generated `Ground Shops` + `Floors 1..3`).
3. Open **Unit Sales Matrix** (`/inventory-sales`) → pick an **`Available`** unit on Floor 2 (e.g., `202`), or click **Add Unit** to create a fresh `3 BHK` unit on Floor 2 (`Carpet: 1240`, `SBA: 1580`, `Rate: ₹6,150/sq.ft`, `PLC: ₹1,00,000`, `Parking: ₹2,50,000`).
   - **Verify:** Unit renders green (`Available`) on the Floor 2 row; indicative total = `₹1,00,67,000`.

### Stage B — Soft Token Hold & Anti-Double-Booking (`Accounts & Sales`)
4. Sign in as **Accounts & Sales** (`9999000003`).
5. Click unit `202` → **Place Token Hold** (`Prospect: Rahul & Meera Kapoor`, `Phone: 9810998877`, `48 Hours`, `Notes: Token cheque ₹1,00,000`).
   - **Verify:** Card turns amber (`On Hold / Token`) with a live ticking countdown timer.
   - **Negative Check:** Attempting `POST /api/v1/units/{unit_id}/hold` again returns **`409 Conflict`**.

### Stage C — Booking, 1-Click Cost Sheet PDF & CLP Payment Plan (`Accounts & Sales`)
6. Click unit `202` → **Convert to Booked** (inherits buyer name `Rahul & Meera Kapoor`).
   - **Verify:** Card turns blue (`Booked`); hold countdown clears.
7. Open the unit's **Cost Sheet Builder** → configure `Negotiated Rate: ₹6,050/sq.ft`, `Discount: ₹50,000`, `PLC: ₹1,00,000`, `Parking: ₹2,50,000`, `Maintenance Deposit: ₹75,000`, `GST: 5%` → Save Cost Sheet (`POST /api/v1/sales/units/{unit_id}/cost-sheets`).
8. Click **Download Cost Sheet PDF** (`GET /api/v1/sales/cost-sheets/{cost_sheet_id}/pdf`).
   - **Verify:** Valid `application/pdf` downloads with **SPR Infra Homes** header, itemized breakdown, GST, Maintenance Deposit, and Total Payable.
9. Assign a **Construction-Linked Payment (CLP)** template bound to that Cost Sheet (`POST /api/v1/sales/units/{unit_id}/payment-schedule`).
   - **Verify:** Schedule installments sum to `100%` of Total Payable and Floor-level installments automatically link to Floor 2's Sprint 1 `ProjectMilestone`s (e.g., *2nd Floor · Slab Casting*).

### Stage D — Buyer KYC Onboarding (`Accounts & Sales`)
10. Open **Buyer Collections** (`/collections`) → select `SPR-IH` → **Add / Update Buyer KYC** for unit `202` (`Primary: Rahul Kapoor`, `Co-Applicant: Meera Kapoor`, `PAN: ABCDE1234F`, `Aadhaar Ref: XXXX-XXXX-4321`, `Email`, `Ghaziabad Address`).
    - **Verify:** Buyer KYC persists (`POST /api/v1/collections/projects/{project_id}/buyers`) and links to unit `202`.

### Stage E — Construction-to-Collection Milestone Trigger (`Site Engineer` → `Owner` → `Accounts & Sales`)
11. Sign in as **Site Engineer** (`9999000002`) → open **Construction Logs** (`/construction`) → select `SPR-IH` → Floor 2 → **Slab Casting**.
12. Log progress at **`100%`** with labor headcounts (e.g., `10 Masons, 16 Helpers`) and upload a site photo.
13. Sign in as **Owner** (`9999000001`) → open **Construction Logs** (`/construction`) → click **Verify** on `2nd Floor · Slab Casting`.
    - **Verify:** Milestone locks as `Verified`.
14. Sign in as **Accounts & Sales** (`9999000003`) → open **Buyer Collections** (`/collections`) → trigger/sync demands (`POST /api/v1/collections/projects/{project_id}/run-demand-trigger`).
    - **Verify:** A `DemandLetter` is automatically generated for unit `202`'s *Slab Casting* installment.
    - **Idempotency Check:** Running the demand trigger a second time creates **`0` duplicate demand letters**.
15. Click **Download Demand Letter PDF** (`GET /api/v1/collections/demand-letters/{demand_id}/pdf`).
    - **Verify:** Valid `application/pdf` downloads with buyer KYC, unit `202`, completed milestone name, installment amount, and due date.

### Stage F — Split-Mode Payment Collection & Sequential Receipt PDF (`Accounts & Sales`)
16. On `/collections`, click **Record Payment** for unit `202` and record two split payments against the demand:
    - Payment 1: `NEFT / RTGS`, `UTR-ICIC-99012`, partial amount.
    - Payment 2: `Cheque` (or `UPI`), remaining balance of the installment.
    - **Verify:** Sequential receipt numbers increment cleanly; demand status moves `partially_paid` → `paid`; Buyer Ledger totals update immediately.
17. Click **Download Receipt PDF** (`GET /api/v1/collections/payments/{payment_id}/receipt.pdf`) for both payments.
    - **Verify:** Valid `application/pdf` downloads showing receipt #, split mode, reference #, and amount.

### Stage G — All 5 Core Legal Documents (`.docx` & `.pdf`) (`Owner` / `Accounts & Sales`)
18. Open **Legal Documents** (`/documents`) → select `SPR-IH` → select unit `202`.
19. Generate and download **both `.docx` and `.pdf`** for each template (`POST /api/v1/documents/projects/{project_id}/generate`, `GET /api/v1/documents/{doc_id}/docx`, `GET /api/v1/documents/{doc_id}/pdf`):
    1. **`bayana_patra`** (*Booking Form & Token Receipt*) — verify token payment & buyer KYC auto-filled.
    2. **`allotment_letter`** (*Allotment Letter*) — verify unit dimensions, floor, facing, and Cost Sheet total auto-filled.
    3. **`bba`** (*Builder-Buyer Agreement*) — verify full payment schedule & buyer/co-applicant details auto-filled.
    4. **`bank_noc`** (*Bank Home Loan NOC*) — enter Bank Name (`HDFC Bank`), Branch (`Indirapuram`), Loan Reference (`HL-2026-88412`) and verify auto-populated NOC.
    5. **`possession_letter`** (*Possession Letter*):
       - **Guardrail Check:** First attempt with unpaid balance remaining → verify system warns/blocks unless Owner override is used (or full balance is settled).
       - Settle remaining balance (or use Owner override as `9999000001`) → generate `possession_letter` `.docx` & `.pdf`.
20. Verify the **Document History / Audit Register** shows all 5 documents with version `v1`, timestamps, and working `.docx` & `.pdf` re-download links.
    - **Versioning Check:** Regenerate `allotment_letter` → verify version increments to **`v2`** while `v1` remains archived.
21. Return to **Unit Sales Matrix** (`/inventory-sales`) → open unit `202` → click **Mark Sold / Handed Over**.
    - **Verify:** Unit transitions to `Sold / Handed Over` and locks from further edits.

---

## Workflow 2: Material Anti-Pilferage & Vendor 3-Way Match (`PO → Gate Photo GRN → Verify/Flag → Vendor Bill → Payout`)

1. **Accounts & Sales / Owner (`/vendors`):** Confirm or add an active supplier in **Supplier Directory** (`GSTIN`, `PAN`, `Bank/IFSC`, `Credit Terms`).
2. **Accounts & Sales (`/inventory`):** Click **Raise PO** → select the registered Vendor, `Cement (PPC 50kg Bag)`, `Qty: 200`, `Rate: ₹390/bag` → **Issue Purchase Order**.
3. **Site Engineer (`/inventory`):** Sign in as `9999000002` → confirm PO unit rate is **hidden** → open **Gate GRNs** → log two deliveries against the PO with mandatory challan photos:
   - GRN A: `120 bags` (clean delivery)
   - GRN B: `30 bags` (damaged bags)
4. **Accounts & Sales (`/inventory`):** Open **Gate GRNs** → click **Verify** on GRN A and **Flag** on GRN B.
5. **Accounts & Sales (`/vendors`):** Open **Vendor Bills (3-Way Match)** → click **Log Vendor Invoice / Advance**:
   - **Guardrail Check:** Confirm GRN B (`Flagged`) is **not** selectable; attempting to bill `150 bags` against GRN A (`120 verified`) returns `400 Bad Request`.
   - Submit valid invoice for `120 bags` linked to GRN A with GST/TDS.
6. **Owner (`/vendors`):** Approve the pending vendor bill → record split-mode payout (`NEFT/RTGS`) → verify **Vendor Payables Ledger** updates `Total PO Value`, `Verified GRN Value`, `Invoiced`, `Paid`, and `Outstanding`.
7. **Site Engineer (`/inventory`):** Log Daily Consumption of `50 bags` → confirm live stock = `Total GRN − Total Consumed` → **Guardrail Check:** attempting consumption exceeding live stock is blocked.

---

## Workflow 3: Contractor Milestone-Gated Payouts (`Work Order → Blocked Tranche → Verify Milestone → Approve & Pay`)

1. **Owner / Accounts & Sales (`/contractors`):** Verify contractor directory excludes `material_supplier` records.
2. Create a **Work Order** for a trade contractor (e.g., `Shree Balaji Civil Works`, `Contract: ₹10,00,000`, `Retention: 5%`).
3. Raise a **Milestone Tranche Bill** linked to an incomplete/unverified floor milestone (e.g., Floor 3 `Brickwork` at `< 100%`).
4. **Owner (`/contractors`):** Attempt to approve the bill → **Verify:** approval is **blocked** by the 100% + Owner verification milestone gate.
5. **Site Engineer → Owner (`/construction`):** Log Floor 3 `Brickwork` to `100%` and **Verify** as Owner.
6. **Owner (`/contractors`):** Approve the tranche bill (succeeds now) → click **Record Payout** with split mode (`NEFT/RTGS`) → verify `Retention Held` (`5%`), `Net Payable`, and `Total Paid` on the Contractor Ledger and **Overview** (`/dashboard`) Owner Dashboard.

---

## Workflow 4: Negative Guardrails & Data Integrity Checklist

| Scenario | Expected Result |
| :--- | :--- |
| Duplicate `unit_number` in same project | `409 Conflict` |
| Create sellable unit on `stilt_basement` or `terrace` | `400 Bad Request` |
| Edit pricing/areas or delete a `booked`/`sold` unit | `409 Conflict` |
| `Accounts & Sales` attempts to cancel a `booked` unit | `403 Forbidden` (Owner only) |
| Jump `available` directly to `sold` | `400 Bad Request` |
| Generate `allotment_letter` / `bba` on an `available` unit | `400 Bad Request` |
| Generate `bank_noc` without bank name/branch/loan ref | `400 Bad Request` |
| Generate any legal doc without Buyer KYC linked | `400 Bad Request` |
| Re-run Demand Trigger for already-demanded milestone | `0` new demand letters created |
| Overpay a contractor bill, vendor bill, or buyer unit | `400 Bad Request` |

---

## Workflow 5: Strict RBAC & Confidentiality Audit Across All 3 Roles

### A. Site Engineer (`9999000002`)
- **Sidebar check:** Only sees `Overview`, `Projects`, `Construction Logs`, `Material & GRN`, `Help & FAQ`.
- **Hidden routes:** `/contractors`, `/vendors`, `/inventory-sales`, `/collections`, `/documents`, `/users` are hidden in sidebar and show **Access Restricted** on direct URL entry.
- **API check (`403 Forbidden`):**
  - `GET /api/v1/dashboard/owner` → `403`
  - `GET /api/v1/contractors/projects/1` → `403`
  - `GET /api/v1/vendors/projects/1` → `403`
  - `GET /api/v1/units/projects/1` → `403`
  - `GET /api/v1/sales/units/1` → `403`
  - `GET /api/v1/collections/projects/1` → `403`
  - `GET /api/v1/documents/projects/1` → `403`
  - `GET /api/v1/users` → `403`
- **Field redaction:** `GET /api/v1/inventory/projects/1` returns `unit_rate: null` on POs.
- **FAQ isolation:** `/faq` shows only site/project/material/account guides with zero links to restricted pages.

### B. Accounts & Sales (`9999000003`)
- Can manage Projects (read), Inventory POs/GRN verification, Contractors (create bills/payouts), Vendors (create bills/payouts), Unit Sales Matrix, Cost Sheets/Plans, Buyer Collections, and Legal Documents.
- **Blocked (`403 Forbidden`):** `GET /api/v1/dashboard/owner`, `GET/POST /api/v1/users`, approving contractor/vendor bills (Owner only), verifying construction milestones (Owner only), cancelling booked units (Owner only), and creating/editing FAQs (`POST/PATCH /api/v1/faqs`).

### C. Owner / Super Admin (`9999000001`)
- Full access across all modules, approvals, Owner Dashboard KPIs, Staff & RBAC management (with self-lockout protection), and custom SOP/FAQ CRUD on `/faq`.

---

## Workflow 6: Strict Input Validation Matrix (Phone, Statutory IDs & Required Fields)

All user-facing forms and backend API endpoints must enforce the following rules (verified in both UI and API `422 Unprocessable Entity` negative tests):

| Field Type | Valid Format / Rule | Mandatory Negative Test Inputs | Affected Screens / Endpoints |
| :--- | :--- | :--- | :--- |
| **Indian Mobile Phone** | Exact `10` digits starting `6–9` (`^[6-9]\d{9}$`); `+91`/`0`/spaces normalized cleanly | `923123112312312312313` (21 digits), `98102` (5 digits), `1234567890` (starts `<6`), `98102abc01` | `/auth`, `/users`, `/contractors`, `/vendors`, `/collections` (Buyer & Co-App), `/inventory-sales` (Hold & Cost Sheet), WhatsApp/SMS Modal |
| **Email (optional)** | Standard `name@domain.tld`, max `255` chars | `bad-email`, `user@domain` | `/users`, `/contractors`, `/vendors`, `/collections` |
| **PAN Number (optional)** | 10-char `^[A-Z]{5}[0-9]{4}[A-Z]$` | `ABC1234`, `12345ABCDE` | `/contractors`, `/vendors`, `/collections` (Buyer & Co-App) |
| **GSTIN (optional)** | 15-char Indian GSTIN | `09AAJFS4321K`, `INVALIDGSTIN123` | `/contractors`, `/vendors` |
| **Bank IFSC (optional)** | 11-char `^[A-Z]{4}0[A-Z0-9]{6}$` | `HDFC1234567`, `BADIFSC` | `/contractors`, `/vendors` |
| **Aadhaar Last-4 (optional)** | Exact `4` digits (or `XXXX-XXXX-4321` → normalized to `4321`) | `123`, `12345`, `abcd` | `/collections` (Buyer KYC) |
| **Required Text** | Trimmed non-whitespace meeting minimum length (`min_len`) | `"   "` (spaces only) | All Create/Edit forms & modals |

# SPR Infra Homes — Real Estate Operations & Sales ERP (`tasks.md`)

Single source of truth for Sprint 1 -> Sprint 2 execution, task approval, status tracking, and Git commit titles.

**Status Legend:**
- `[ ]` Pending
- `[~]` In Progress (approved by developer)
- `[x]` Completed & Verified

---

## Sprint 1 (Priority 1): Construction & Procurement Management

### `[T1.1]` Workspace Infrastructure, Docker Compose & Base App Skeletons
- **Status:** `[ ]`
- **Commit Title:** `[T1.1] Workspace Infrastructure, Docker Compose & Base App Skeletons`
- **Completed At:** `-`

#### Subtasks
- `[ ]` **`[T1.1.1]` Docker Compose, Makefile, Dev Script & Multi-Arch Container Setup**
  - **Commit Title:** `[T1.1.1] Docker Compose, Makefile, Dev Script & Multi-Arch Container Setup`
  - **Completed At:** `-`
  - **Deliverables:** Root `docker-compose.yml` (`postgres`, `backend` on `:8000`, `frontend` on `:3000`), `Makefile` (`up`, `dev`, `down`, `test`, `logs`), `dev.sh`, `.env.example`, `.gitignore`, and `linux/arm64` + `linux/amd64` compatible Dockerfiles with persistent Docker volumes for PostgreSQL and local media storage.
- `[ ]` **`[T1.1.2]` Backend FastAPI Skeleton, Alembic & Local Storage Abstraction**
  - **Commit Title:** `[T1.1.2] Backend FastAPI Skeleton, Alembic & Local Storage Abstraction`
  - **Completed At:** `-`
  - **Deliverables:** `backend/app/` layout per `backend/AGENTS.md` (`api/v1/`, `services/`, `models/`, `db/models/`, `db/repositories/`), SQLAlchemy + Alembic config, `/api/v1/health` endpoint, `StorageService` interface with Docker-volume local filesystem implementation, and `backend/tests/` pytest setup.
- `[ ]` **`[T1.1.3]` Frontend Next.js 16 Skeleton & Fresh SPR Theme Architecture**
  - **Commit Title:** `[T1.1.3] Frontend Next.js 16 Skeleton & Fresh SPR Theme Architecture`
  - **Completed At:** `-`
  - **Deliverables:** `frontend/` Next.js 16 + React 19 + TypeScript 5 + Tailwind v4 setup per `frontend/AGENTS.md`, fresh SPR Infra Homes themes (`spr-website` & `spr-employees`) in `src/theme/themes.ts`, updated `frontend/AGENTS.md` & `frontend/THEMES.md`, `src/utils/api.ts`, `src/components/ErrorBoundary.tsx`, and public landing page (`src/app/page.tsx`).

---

### `[T1.2]` User Directory, Local Session Auth & Role-Based Access Control (RBAC)
- **Status:** `[ ]`
- **Commit Title:** `[T1.2] User Directory, Local Session Auth & Role-Based Access Control (RBAC)`
- **Completed At:** `-`
- **Note:** Mobile OTP / WhatsApp / SMS gateway is deferred to `[T3.1]` per developer direction; this task implements local session/token authentication with strict RBAC across all three roles (`owner`, `site_engineer`, `accounts_sales`).

#### Subtasks
- `[ ]` **`[T1.2.1]` User Model, Repository & Local Session Auth Endpoints**
  - **Commit Title:** `[T1.2.1] User Model, Repository & Local Session Auth Endpoints`
  - **Completed At:** `-`
  - **Deliverables:** `User` SQLAlchemy model & repository (`owner`, `site_engineer`, `accounts_sales`, phone, name, active status, project assignments), Pydantic schemas, auth service, `/api/v1/auth/login`, `/api/v1/auth/me`, `/api/v1/auth/logout`, and `/api/v1/users` (Owner-only user management).
- `[ ]` **`[T1.2.2]` Strict RBAC Guards & Field-Level Data Isolation**
  - **Commit Title:** `[T1.2.2] Strict RBAC Guards & Field-Level Data Isolation`
  - **Completed At:** `-`
  - **Deliverables:** FastAPI role dependencies ensuring `site_engineer` cannot access buyer sale prices, payment collections, or owner profit margins, and `accounts_sales` cannot alter verified site engineering milestone logs or delete audit trails; unit tests in `backend/tests/` verifying role enforcement.
- `[ ]` **`[T1.2.3]` Frontend Auth Flow & Role-Aware Responsive Shell**
  - **Commit Title:** `[T1.2.3] Frontend Auth Flow & Role-Aware Responsive Shell`
  - **Completed At:** `-`
  - **Deliverables:** `src/app/auth/page.tsx`, server-side session check in `src/app/(loggedIn)/layout.tsx`, and mobile-first `loggedInShell.tsx` adapting navigation per user role.

---

### `[T1.3]` Multi-Project & Building/Floor Hierarchy Setup
- **Status:** `[ ]`
- **Commit Title:** `[T1.3] Multi-Project & Building/Floor Hierarchy Setup`
- **Completed At:** `-`

#### Subtasks
- `[ ]` **`[T1.3.1]` Project Master & Floor Hierarchy Models, Services & APIs**
  - **Commit Title:** `[T1.3.1] Project Master & Floor Hierarchy Models, Services & APIs`
  - **Completed At:** `-`
  - **Deliverables:** `Project` (name, plot address, total plot area, total floors, start date, target completion date, status: `Planning` / `Under Construction` / `Completed`) and `BuildingFloor` (Stilt/Basement, Ground Floor Shops, Floors 1..N, sort order) DB models, repositories, services, `/api/v1/projects` CRUD APIs, and unit tests.
- `[ ]` **`[T1.3.2]` Master Data Seed Script (Ghaziabad Projects, Stages, Materials, Vendors)**
  - **Commit Title:** `[T1.3.2] Master Data Seed Script (Ghaziabad Projects, Stages, Materials, Vendors)`
  - **Completed At:** `-`
  - **Deliverables:** Idempotent CLI/module seed script populating 3+ sample Ghaziabad projects with floor hierarchies, standardized construction stages, standard materials catalog, and sample contractors/suppliers for local dev & UAT.
- `[ ]` **`[T1.3.3]` Frontend Project Master & Building/Floor Setup UI**
  - **Commit Title:** `[T1.3.3] Frontend Project Master & Building/Floor Setup UI`
  - **Completed At:** `-`
  - **Deliverables:** Project list/detail pages, create/edit project modal, and floor hierarchy builder inside `(loggedIn)/projects/`.

---

### `[T1.4]` Floor-Wise Construction Milestone Tracker & Mobile Site Engineer Logs
- **Status:** `[ ]`
- **Commit Title:** `[T1.4] Floor-Wise Construction Milestone Tracker & Mobile Site Engineer Logs`
- **Completed At:** `-`

#### Subtasks
- `[ ]` **`[T1.4.1]` Standardized Construction Stages & Milestone Engine**
  - **Commit Title:** `[T1.4.1] Standardized Construction Stages & Milestone Engine`
  - **Completed At:** `-`
  - **Deliverables:** DB models (`ConstructionStage`, `ProjectMilestone`) covering project-level milestones (Excavation, Foundation/Footing, Plinth Beam, Terrace Waterproofing, Lift Installation, Exterior Paint, Handover) and repeating floor-wise stages (Column & Beam Casting, Slab Casting, Brickwork, Plastering, Concealed Electrical & Plumbing, Flooring/Tiling, Door/Window Frames, Putty & Primer), auto-generation of milestones on floor setup, APIs, and unit tests.
- `[ ]` **`[T1.4.2]` Site Engineer Daily Logs, Labor Headcounts & Timestamped Photo Uploads**
  - **Commit Title:** `[T1.4.2] Site Engineer Daily Logs, Labor Headcounts & Timestamped Photo Uploads`
  - **Completed At:** `-`
  - **Deliverables:** `SiteProgressLog` & `SitePhoto` DB models (immutable audit trail, completion `0%–100%`, labor headcounts for Masons, Helpers, Electricians, Plumbers), authenticated media upload/serve endpoints via `StorageService`, and unit tests.
- `[ ]` **`[T1.4.3]` Mobile-First Site Engineer Progress Log UI**
  - **Commit Title:** `[T1.4.3] Mobile-First Site Engineer Progress Log UI`
  - **Completed At:** `-`
  - **Deliverables:** Responsive mobile-friendly site log interface in `(loggedIn)/construction/` with floor/stage checklist, completion slider, photo capture/upload, and daily labor headcount entry.

---

### `[T1.5]` Material Inventory, BOQ Budgets & Anti-Pilferage Stock Control
- **Status:** `[ ]`
- **Commit Title:** `[T1.5] Material Inventory, BOQ Budgets & Anti-Pilferage Stock Control`
- **Completed At:** `-`

#### Subtasks
- `[ ]` **`[T1.5.1]` Material Master & Project BOQ Budgets (Estimated vs. Actual)**
  - **Commit Title:** `[T1.5.1] Material Master & Project BOQ Budgets (Estimated vs. Actual)`
  - **Completed At:** `-`
  - **Deliverables:** `Material` catalog (Cement bags, TMT Steel bars by mm, Bricks/AAC blocks, Sand, Aggregate, Tiles, Sanitaryware, Paint, Electrical Wires, reorder thresholds) and `BOQBudget` (estimated quantity & budget per project/material vs. actual consumed/spent) DB models, APIs, and unit tests.
- `[ ]` **`[T1.5.2]` 3-Step Stock Ledger (`PO -> GRN -> Consumption`) & Overrun/Low-Stock Alerts**
  - **Commit Title:** `[T1.5.2] 3-Step Stock Ledger (PO -> GRN -> Consumption) & Overrun/Low-Stock Alerts`
  - **Completed At:** `-`
  - **Deliverables:** `PurchaseOrder`, `GoodsReceiptNote` (requiring delivery challan/weighbridge slip photo), and `MaterialConsumption` DB models & services computing live site stock (`Total GRN - Total Consumed`), preventing consumption above available stock, flagging low-stock and BOQ overrun alerts, and unit tests.
- `[ ]` **`[T1.5.3]` Frontend Inventory, BOQ, PO, Gate GRN & Consumption UI**
  - **Commit Title:** `[T1.5.3] Frontend Inventory, BOQ, PO, Gate GRN & Consumption UI`
  - **Completed At:** `-`
  - **Deliverables:** Views in `(loggedIn)/inventory/` for Material Master & BOQ Estimated vs. Actual comparison, Purchase Order creation (`Accounts & Sales` / `Owner`), Gate GRN photo receipt, and Daily Material Consumption (`Site Engineer`).

---

### `[T1.6]` Contractor & Vendor Directory, Milestone-Linked Payouts & Ledger
- **Status:** `[ ]`
- **Commit Title:** `[T1.6] Contractor & Vendor Directory, Milestone-Linked Payouts & Ledger`
- **Completed At:** `-`

#### Subtasks
- `[ ]` **`[T1.6.1]` Contractor & Vendor Directory (PAN/GST, Bank & Agreed Rates)**
  - **Commit Title:** `[T1.6.1] Contractor & Vendor Directory (PAN/GST, Bank & Agreed Rates)`
  - **Completed At:** `-`
  - **Deliverables:** `VendorContractor` & `ContractorWorkOrder` DB models (civil, electrical, plumbing, flooring contractors + material suppliers; PAN, GSTIN, bank details, agreed work rates), CRUD APIs, and unit tests.
- `[ ]` **`[T1.6.2]` Milestone-Linked Payouts, Advances, Retention & Net Balance Ledger**
  - **Commit Title:** `[T1.6.2] Milestone-Linked Payouts, Advances, Retention & Net Balance Ledger`
  - **Completed At:** `-`
  - **Deliverables:** `ContractorBill` & `ContractorPayment` models/services enforcing milestone verification (e.g., floor milestone must be 100% complete before releasing milestone tranche), tracking advances paid, retention money held, and net payable balances, plus unit tests.
- `[ ]` **`[T1.6.3]` Frontend Contractor Directory & Payout Ledger UI**
  - **Commit Title:** `[T1.6.3] Frontend Contractor Directory & Payout Ledger UI`
  - **Completed At:** `-`
  - **Deliverables:** Directory, work order assignment, milestone-linked bill/tranche approval, and vendor ledger UI in `(loggedIn)/contractors/`.

---

### `[T1.7]` Phase 1 Owner Dashboard & Reporting
- **Status:** `[ ]`
- **Commit Title:** `[T1.7] Phase 1 Owner Dashboard & Reporting`
- **Completed At:** `-`

#### Subtasks
- `[ ]` **`[T1.7.1]` Owner Dashboard Aggregation APIs**
  - **Commit Title:** `[T1.7.1] Owner Dashboard Aggregation APIs`
  - **Completed At:** `-`
  - **Deliverables:** `/api/v1/dashboard/owner` endpoint aggregating real-time construction completion % across active projects, expenditure to date vs. project/BOQ budgets, live on-site stock summary (Cement, Steel, Bricks, etc.) + low-stock/overrun alerts, pending contractor bills, and recent site photo feed (restricted to `owner`), plus unit tests.
- `[ ]` **`[T1.7.2]` Frontend Phase 1 Owner Dashboard UI**
  - **Commit Title:** `[T1.7.2] Frontend Phase 1 Owner Dashboard UI`
  - **Completed At:** `-`
  - **Deliverables:** Executive dashboard in `(loggedIn)/dashboard/` displaying project completion progress bars, spend vs. budget breakdown, live stock summary cards with alerts, pending contractor bills, and filterable timestamped site photo feed.

---

## Sprint 2 (Priority 2): Inventory, Sales & Document Automation

### `[T2.1]` Live Interactive Unit Inventory Matrix
- **Status:** `[ ]`
- **Commit Title:** `[T2.1] Live Interactive Unit Inventory Matrix`
- **Completed At:** `-`

#### Subtasks
- `[ ]` **`[T2.1.1]` Unit Master Model, CRUD APIs & Hold Auto-Expiry Logic**
  - **Commit Title:** `[T2.1.1] Unit Master Model, CRUD APIs & Hold Auto-Expiry Logic`
  - **Completed At:** `-`
  - **Deliverables:** `Unit` DB model (1–5 BHK & Commercial Shops, unit number, floor FK, carpet area, super built-up area, facing, base rate/sq.ft, PLC, parking allocation, status: `Available`, `On Hold / Token`, `Booked`, `Sold / Handed Over`, `hold_expires_at`), transactional lock preventing double-bookings, automatic release of expired holds, APIs, and unit tests.
- `[ ]` **`[T2.1.2]` Frontend Real-Time Color-Coded Floor Grid UI**
  - **Commit Title:** `[T2.1.2] Frontend Real-Time Color-Coded Floor Grid UI`
  - **Completed At:** `-`
  - **Deliverables:** Interactive floor-by-floor unit matrix in `(loggedIn)/inventory-sales/` with color-coded statuses, live hold countdown timer, unit configuration modal, and strict RBAC hiding pricing/sales actions from `site_engineer`.

---

### `[T2.2]` Dynamic Cost Sheet Generator & Payment Plan Engine
- **Status:** `[ ]`
- **Commit Title:** `[T2.2] Dynamic Cost Sheet Generator & Payment Plan Engine`
- **Completed At:** `-`

#### Subtasks
- `[ ]` **`[T2.2.1]` Cost Sheet Pricing Engine & 1-Click Branded PDF Generator**
  - **Commit Title:** `[T2.2.1] Cost Sheet Pricing Engine & 1-Click Branded PDF Generator`
  - **Completed At:** `-`
  - **Deliverables:** Cost sheet calculation service (Base Price, negotiated rate/discount, PLC, Parking, Maintenance Deposit, configurable GST, Total Payable), branded PDF generation endpoint, and unit tests.
- `[ ]` **`[T2.2.2]` Flexible Payment Plans (CLP Tied to Phase 1 Milestones & Time-Linked)**
  - **Commit Title:** `[T2.2.2] Flexible Payment Plans (CLP Tied to Phase 1 Milestones & Time-Linked)`
  - **Completed At:** `-`
  - **Deliverables:** `PaymentPlanTemplate` & `UnitPaymentSchedule` DB models supporting Construction-Linked Plans (linked to Phase 1 `ProjectMilestone` completion) and Down-Payment / Time-Linked schedules, APIs, and unit tests.
- `[ ]` **`[T2.2.3]` Frontend Cost Sheet Builder & Payment Plan Configurator UI**
  - **Commit Title:** `[T2.2.3] Frontend Cost Sheet Builder & Payment Plan Configurator UI`
  - **Completed At:** `-`
  - **Deliverables:** Interactive unit cost sheet form with live breakdown, 1-click PDF download, and CLP/Time-Linked plan assignment UI.

---

### `[T2.3]` Automated Demand Letters & Buyer Collection Ledger
- **Status:** `[ ]`
- **Commit Title:** `[T2.3] Automated Demand Letters & Buyer Collection Ledger`
- **Completed At:** `-`

#### Subtasks
- `[ ]` **`[T2.3.1]` Construction-to-Collection Trigger & Payment Demand Letter PDFs**
  - **Commit Title:** `[T2.3.1] Construction-to-Collection Trigger & Payment Demand Letter PDFs`
  - **Completed At:** `-`
  - **Deliverables:** Event/service hook triggered when a Sprint 1 milestone hits `100%` completion, flagging all booked CLP buyers for that floor/milestone, creating `DemandLetter` records with due dates, generating ready-to-send Payment Demand Letter PDFs, and unit tests.
- `[ ]` **`[T2.3.2]` Buyer KYC, Payment Collection Ledger & Numbered Receipt PDFs**
  - **Commit Title:** `[T2.3.2] Buyer KYC, Payment Collection Ledger & Numbered Receipt PDFs`
  - **Completed At:** `-`
  - **Deliverables:** `Buyer` (KYC details) and `BuyerPayment` (split modes: `Cheque`, `NEFT/RTGS`, `UPI`, `Cash`, reference numbers, sequential receipt numbers) DB models, overdue balance ledger APIs, numbered Payment Receipt PDF generator, and unit tests.
- `[ ]` **`[T2.3.3]` Frontend Buyer Ledger, Demand Letters & Receipt Collection UI**
  - **Commit Title:** `[T2.3.3] Frontend Buyer Ledger, Demand Letters & Receipt Collection UI`
  - **Completed At:** `-`
  - **Deliverables:** Buyer directory, installment ledger with overdue highlights, triggered demand letters queue (PDF download), and split-mode payment recording with receipt PDF generation in `(loggedIn)/collections/`.

---

### `[T2.4]` Standard Legal Document Generation (5 Core `.docx` & `.pdf` Templates)
- **Status:** `[ ]`
- **Commit Title:** `[T2.4] Standard Legal Document Generation (5 Core .docx & .pdf Templates)`
- **Completed At:** `-`

#### Subtasks
- `[ ]` **`[T2.4.1]` `.docx` & `.pdf` Template Engine for 5 Core Legal Documents**
  - **Commit Title:** `[T2.4.1] .docx & .pdf Template Engine for 5 Core Legal Documents`
  - **Completed At:** `-`
  - **Deliverables:** Template rendering service auto-populating Buyer KYC, Unit, Cost Sheet, and Payment records into ready-to-print `.docx` and `.pdf` files for: (1) Booking Form & Token Receipt (*Bayana Patra*), (2) Allotment Letter, (3) Builder-Buyer Agreement (BBA) / Agreement to Sell, (4) No Objection Certificate (NOC) for Bank Home Loan, (5) Possession Letter & Handover Checklist, plus unit tests.
- `[ ]` **`[T2.4.2]` Document Generation History APIs & Frontend Legal Document Center**
  - **Commit Title:** `[T2.4.2] Document Generation History APIs & Frontend Legal Document Center`
  - **Completed At:** `-`
  - **Deliverables:** `GeneratedDocument` audit table, APIs to generate/download `.docx` and `.pdf`, and Frontend Document Automation UI in `(loggedIn)/documents/`.

---

## Deferred / Later Phase (Skipped for Now)

### `[T3.1]` Mobile OTP Authentication & Automated WhatsApp/SMS Stakeholder Alerts
- **Status:** `[ ]` *(Deferred per developer instruction)*
- **Commit Title:** `[T3.1] Mobile OTP Authentication & Automated WhatsApp/SMS Stakeholder Alerts`
- **Completed At:** `-`

#### Subtasks
- `[ ]` **`[T3.1.1]` Mobile OTP Login Gateway (WhatsApp Cloud API / MSG91 / Gupshup)**
  - **Commit Title:** `[T3.1.1] Mobile OTP Login Gateway (WhatsApp Cloud API / MSG91 / Gupshup)`
  - **Completed At:** `-`
- `[ ]` **`[T3.1.2]` Automated WhatsApp/SMS Alerts (Daily Site Logs, Low Stock, Demand Letters, Receipts)**
  - **Commit Title:** `[T3.1.2] Automated WhatsApp/SMS Alerts (Daily Site Logs, Low Stock, Demand Letters, Receipts)`
  - **Completed At:** `-`

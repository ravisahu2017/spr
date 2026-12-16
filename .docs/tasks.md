# SPR Infra Homes — Real Estate Operations & Sales ERP (`tasks.md`)

Single source of truth for Sprint 1 → Sprint 2 execution, task approval, status tracking, and Git commit titles.

**Status Legend:** `not picked` Pending · `in progress` In Progress (approved) · `completed` Completed & Verified

---

## Overall Progress

| Phase | Tasks | Subtasks | Completed (Tasks / Subtasks) | Progress |
| :--- | :---: | :---: | :---: | :---: |
| **Sprint 1 — Construction & Procurement** | 8 | 20 | 8 / 20 | `completed` (`T1.0`–`T1.7` done) |
| **Sprint 1.1 — Contractors & Vendors Split (CR)** | 1 | 3 | 1 / 3 | `completed` (`T1.9` done) |
| **Operations — Production & Staging Deployment** | 1 | 2 | 1 / 2 | `completed` (`T1.10` done) |
| **Sprint 2 — Inventory, Sales & Docs** | 6 | 14 | 5 / 11 | `in progress` (`T2.1`–`T2.5` done · `T2.6` pending) |
| **Deferred — OTP, WhatsApp/SMS & Public Website** | 2 | 4 | 0 / 0 | Deferred per developer |

---

## Sprint 1 (Priority 1): Construction & Procurement Management

> **Stories:** [`auth_rbac_story.md`](./auth_rbac_story.md) · [`projects_floors_story.md`](./projects_floors_story.md) · [`construction_tracker_story.md`](./construction_tracker_story.md) · [`material_inventory_story.md`](./material_inventory_story.md) · [`contractor_story.md`](./contractor_story.md) · [`vendor_story.md`](./vendor_story.md) · [`owner_dashboard_story.md`](./owner_dashboard_story.md)

| ID | Status | Task / Subtask | Commit Title | Deliverables | Completed At |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`[T1.0]`** | `completed` | **Initial Monorepo Setup, Git Ignore & Sprint Backlog** | `[T1.0] Initial Monorepo Setup, Git Ignore & Sprint Backlog` | Root & service `.gitignore` files, `AGENTS.md`, `backend/AGENTS.md`, `frontend/AGENTS.md`, `spr_proposal_v2.pdf`, `tasks.md`, `client_facing_features.md` (commit `b6cbe48`) | `2026-11-30 09:50 IST` |
| **`[T1.1]`** | `completed` | **Workspace Infrastructure, Docker Compose & Base App Skeletons** | `[T1.1] Workspace Infrastructure, Docker Compose & Base App Skeletons` | Full containerized dev environment + backend/frontend base skeletons | `2026-11-30 14:32 IST` |
| ↳ `[T1.1.1]` | `completed` | Docker Compose, Makefile, Dev Script & Multi-Arch Container Setup | `[T1.1.1] Docker Compose, Makefile, Dev Script & Multi-Arch Container Setup` | `docker-compose.yml` (`postgres`, `backend:8000`, `frontend:3000`), `Makefile`, `dev.sh`, `.env.example`, multi-arch (`arm64`/`amd64`) Dockerfiles, persistent volumes | `2026-11-30 14:32 IST` |
| ↳ `[T1.1.2]` | `completed` | Backend FastAPI Skeleton, Alembic & Local Storage Abstraction | `[T1.1.2] Backend FastAPI Skeleton, Alembic & Local Storage Abstraction` | `backend/app/` (`api/v1/`, `services/`, `models/`, `db/models/`, `db/repositories/`), SQLAlchemy + Alembic, `/api/v1/health`, `StorageService` (Docker volume), pytest setup | `2026-11-30 14:32 IST` |
| ↳ `[T1.1.3]` | `completed` | Frontend Next.js 16 Skeleton & Fresh SPR Theme Architecture | `[T1.1.3] Frontend Next.js 16 Skeleton & Fresh SPR Theme Architecture` | `frontend/` Next.js 16 + React 19 + TS + Tailwind v4, fresh `spr-website` & `spr-employees` themes (`src/theme/themes.ts`), updated `frontend/AGENTS.md` & `THEMES.md`, `api.ts`, `ErrorBoundary.tsx`, `page.tsx` | `2026-11-30 14:32 IST` |
| **`[T1.2]`** | `completed` | **User Directory, Local Session Auth & Role-Based Access Control (RBAC)** | `[T1.2] User Directory, Local Session Auth & Role-Based Access Control (RBAC)` | Local session auth + strict RBAC across `owner`, `site_engineer`, `accounts_sales` *(OTP deferred to `[T3.1]`)* | `2026-11-30 17:55 IST` |
| ↳ `[T1.2.1]` | `completed` | User Model, Repository & Local Session Auth Endpoints | `[T1.2.1] User Model, Repository & Local Session Auth Endpoints` | `User` model & repo, Pydantic schemas, `/api/v1/auth/login`, `/me`, `/logout`, `/api/v1/users` (Owner-only) | `2026-11-30 17:55 IST` |
| ↳ `[T1.2.2]` | `completed` | Strict RBAC Guards & Field-Level Data Isolation | `[T1.2.2] Strict RBAC Guards & Field-Level Data Isolation` | FastAPI role guards hiding pricing/collections/margins from `site_engineer` and locking verified site logs/audit trails from `accounts_sales` + unit tests | `2026-11-30 17:55 IST` |
| ↳ `[T1.2.3]` | `completed` | Frontend Auth Flow & Role-Aware Responsive Shell | `[T1.2.3] Frontend Auth Flow & Role-Aware Responsive Shell` | `src/app/auth/page.tsx`, `(loggedIn)/layout.tsx` cookie guard, mobile-first `loggedInShell.tsx` | `2026-11-30 17:55 IST` |
| **`[T1.3]`** | `completed` | **Multi-Project & Building/Floor Hierarchy Setup** | `[T1.3] Multi-Project & Building/Floor Hierarchy Setup` | Multi-project master + physical floor hierarchy + seed data | `2026-11-30 18:58 IST` |
| ↳ `[T1.3.1]` | `completed` | Project Master & Floor Hierarchy Models, Services & APIs | `[T1.3.1] Project Master & Floor Hierarchy Models, Services & APIs` | `Project` & `BuildingFloor` (Stilt/Basement, Ground Shops, Floors 1..N) models, repos, services, `/api/v1/projects` CRUD + unit tests | `2026-11-30 18:58 IST` |
| ↳ `[T1.3.2]` | `completed` | Master Data Seed Script (Ghaziabad Projects, Stages, Materials, Vendors) | `[T1.3.2] Master Data Seed Script (Ghaziabad Projects, Stages, Materials, Vendors)` | Idempotent seed script for 3+ Ghaziabad projects, floor hierarchies, standard stages, materials, and vendors/contractors | `2026-11-30 18:58 IST` |
| ↳ `[T1.3.3]` | `completed` | Frontend Project Master & Building/Floor Setup UI | `[T1.3.3] Frontend Project Master & Building/Floor Setup UI` | Project list/detail pages, create/edit modal, floor hierarchy builder in `(loggedIn)/projects/` | `2026-11-30 18:58 IST` |
| **`[T1.4]`** | `completed` | **Floor-Wise Construction Milestone Tracker & Mobile Site Engineer Logs** | `[T1.4] Floor-Wise Construction Milestone Tracker & Mobile Site Engineer Logs` | Standardized construction checklists, daily progress logs, labor headcounts & site photos | `2026-12-01 15:59 IST` |
| ↳ `[T1.4.1]` | `completed` | Standardized Construction Stages & Milestone Engine | `[T1.4.1] Standardized Construction Stages & Milestone Engine` | `ConstructionStage` & `ProjectMilestone` (project-level & repeating floor-wise stages), auto-generation per floor, APIs + unit tests | `2026-12-01 15:59 IST` |
| ↳ `[T1.4.2]` | `completed` | Site Engineer Daily Logs, Labor Headcounts & Timestamped Photo Uploads | `[T1.4.2] Site Engineer Daily Logs, Labor Headcounts & Timestamped Photo Uploads` | `SiteProgressLog` & `SitePhoto` immutable logs (`0%–100%`, Masons/Helpers/Electricians/Plumbers), authenticated media upload/serve via `StorageService` + unit tests | `2026-12-01 15:59 IST` |
| ↳ `[T1.4.3]` | `completed` | Mobile-First Site Engineer Progress Log UI | `[T1.4.3] Mobile-First Site Engineer Progress Log UI` | Touch-friendly `(loggedIn)/construction/` view with floor/stage checklist, % slider, photo upload, labor headcounts | `2026-12-01 15:59 IST` |
| **`[T1.5]`** | `completed` | **Material Inventory, BOQ Budgets & Anti-Pilferage Stock Control** | `[T1.5] Material Inventory, BOQ Budgets & Anti-Pilferage Stock Control` | Material catalog, BOQ Estimated vs. Actual, and 3-step stock ledger (`PO -> GRN -> Consumption`) | `2026-12-01 17:30 IST` |
| ↳ `[T1.5.1]` | `completed` | Material Master & Project BOQ Budgets (Estimated vs. Actual) | `[T1.5.1] Material Master & Project BOQ Budgets (Estimated vs. Actual)` | `Material` catalog (Cement, TMT Steel by mm, Bricks/AAC, Sand, Aggregate, Tiles, Sanitaryware, Paint, Wires) & `BOQBudget` APIs + unit tests | `2026-12-01 17:30 IST` |
| ↳ `[T1.5.2]` | `completed` | 3-Step Stock Ledger (`PO -> GRN -> Consumption`) & Overrun/Low-Stock Alerts | `[T1.5.2] 3-Step Stock Ledger (PO -> GRN -> Consumption) & Overrun/Low-Stock Alerts` | `PurchaseOrder`, `GoodsReceiptNote` (mandatory challan/weighbridge slip photo), `MaterialConsumption`, live stock (`Total GRN - Total Consumed`), alerts + unit tests | `2026-12-01 17:30 IST` |
| ↳ `[T1.5.3]` | `completed` | Frontend Inventory, BOQ, PO, Gate GRN & Consumption UI | `[T1.5.3] Frontend Inventory, BOQ, PO, Gate GRN & Consumption UI` | `(loggedIn)/inventory/` views for Material Master, BOQ vs. Actual, POs, Gate GRN photo capture, and Daily Consumption | `2026-12-01 17:30 IST` |
| **`[T1.6]`** | `completed` | **Contractor & Vendor Directory, Milestone-Linked Payouts & Ledger** | `[T1.6] Contractor & Vendor Directory, Milestone-Linked Payouts & Ledger` | Vendor/contractor records, milestone-gated payouts, advances, retention & balances | `2026-12-01 18:38 IST` |
| ↳ `[T1.6.1]` | `completed` | Contractor & Vendor Directory (PAN/GST, Bank & Agreed Rates) | `[T1.6.1] Contractor & Vendor Directory (PAN/GST, Bank & Agreed Rates)` | `VendorContractor` & `ContractorWorkOrder` models (civil, electrical, plumbing, flooring, suppliers; PAN/GSTIN, bank, rates) CRUD + unit tests | `2026-12-01 18:38 IST` |
| ↳ `[T1.6.2]` | `completed` | Milestone-Linked Payouts, Advances, Retention & Net Balance Ledger | `[T1.6.2] Milestone-Linked Payouts, Advances, Retention & Net Balance Ledger` | `ContractorBill` & `ContractorPayment` enforcing 100% milestone completion gate before tranche release, advances, retention, net balance + unit tests | `2026-12-01 18:38 IST` |
| ↳ `[T1.6.3]` | `completed` | Frontend Contractor Directory & Payout Ledger UI | `[T1.6.3] Frontend Contractor Directory & Payout Ledger UI` | Directory, work orders, milestone-linked payout approvals, and ledger in `(loggedIn)/contractors/` | `2026-12-01 18:38 IST` |
| **`[T1.7]`** | `completed` | **Phase 1 Owner Dashboard & Reporting** | `[T1.7] Phase 1 Owner Dashboard & Reporting` | Executive Owner dashboard across active Ghaziabad projects | `2026-12-01 19:06 IST` |
| ↳ `[T1.7.1]` | `completed` | Owner Dashboard Aggregation APIs | `[T1.7.1] Owner Dashboard Aggregation APIs` | `/api/v1/dashboard/owner` (completion %, spend vs. budget, live stock summary + alerts, pending bills, photo feed; Owner-only) + unit tests | `2026-12-01 19:06 IST` |
| ↳ `[T1.7.2]` | `completed` | Frontend Phase 1 Owner Dashboard UI | `[T1.7.2] Frontend Phase 1 Owner Dashboard UI` | `(loggedIn)/dashboard/` progress bars, spend vs. budget cards, stock alert badges, pending bills, site photo feed | `2026-12-01 19:06 IST` |

---

## Sprint 1.1 (Change Request): Separate Contractors & Vendors

> **Specs:** [`prd_separate_contractors_tab.md`](./prd_separate_contractors_tab.md) · [`prd_dedicated_vendors_tab.md`](./prd_dedicated_vendors_tab.md) · [`contractor_story.md`](./contractor_story.md) · [`vendor_story.md`](./vendor_story.md)

| ID | Status | Task / Subtask | Commit Title | Deliverables | Completed At |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`[T1.9]`** | `completed` | **Separate Contractors & Vendors Tabs and Procurement-to-Pay Workflow** | `[T1.9] Separate Contractors & Vendors Tabs and Procurement-to-Pay Workflow` | Isolated `/contractors` tab, dedicated `/vendors` tab, PO-to-Vendor FK linkage, 3-way matched Vendor Bills & Payables Ledger | `2026-12-11 12:47 IST` |
| ↳ `[T1.9.1]` | `completed` | Backend Contractor Isolation, Vendor Directory & PO-to-Vendor Linkage | `[T1.9.1] Backend Contractor Isolation, Vendor Directory & PO-to-Vendor Linkage` | Scope `/contractors` endpoints to trade contractors only; expose `/vendors` directory CRUD (`material_supplier`, credit terms, supplied categories); Alembic migration adding `PurchaseOrder.vendor_id` FK + backfill from `vendor_name` + unit tests | `2026-12-11 12:47 IST` |
| ↳ `[T1.9.2]` | `completed` | Backend 3-Way Matched Vendor Bills (`PO + Verified GRN`), Approvals & Ledger | `[T1.9.2] Backend 3-Way Matched Vendor Bills (PO + Verified GRN), Approvals & Ledger` | `VendorBill`, `VendorBillGrn` & `VendorPayment` models/repos/services enforcing `Invoiced Qty <= Verified GRN Qty`, blocking `flagged`/`pending` GRNs, Owner approval gate, split-mode payouts, Vendor Payables Ledger, RBAC hiding rates/payouts from `site_engineer` + unit tests | `2026-12-11 12:47 IST` |
| ↳ `[T1.9.3]` | `completed` | Frontend `Contractors` Scope Isolation, Dedicated `Vendors` Tab & PO Picker UI | `[T1.9.3] Frontend Contractors Scope Isolation, Dedicated Vendors Tab & PO Picker UI` | Sidebar `Vendors` tab (`/vendors`) in `loggedInShell.tsx`; restrict `/contractors` to execution trades only; update `Material & GRN` PO form to pick registered Vendor; build `/vendors` Directory, Bills, Payments & Payables Ledger UI + ESLint/Next build | `2026-12-11 12:47 IST` |

---

## Operations: Production & Staging Deployment

| ID | Status | Task / Subtask | Commit Title | Deliverables | Completed At |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`[T1.10]`** | `completed` | **Production & Staging Deployment Infrastructure (OCI `linux/arm64` + HTTPS)** | `[T1.10] Production & Staging Deployment Infrastructure (OCI linux/arm64 + HTTPS)` | Production Compose + Caddy auto-HTTPS, Next.js build-arg, Owner bootstrap CLI, one-command `deploy.sh` & backup scripts | `2026-12-14 10:18 IST` |
| ↳ `[T1.10.1]` | `completed` | Production Docker Compose, Next.js Build-Arg & Hardened Env Config | `[T1.10.1] Production Docker Compose, Next.js Build-Arg & Hardened Env Config` | `docker-compose.prod.yml` (`postgres`, `backend`, `frontend` `runner`, `caddy`), `frontend/Dockerfile` `ARG NEXT_PUBLIC_API_URL`, `COOKIE_SECURE` setting, `.dockerignore` files, `.env.prod.example`, `Makefile` prod targets | `2026-12-14 10:18 IST` |
| ↳ `[T1.10.2]` | `completed` | Reverse Proxy, One-Command Deploy Script, Owner Bootstrap CLI & Backup Script | `[T1.10.2] Reverse Proxy, One-Command Deploy Script, Owner Bootstrap CLI & Backup Script` | `app.db.create_owner` CLI + unit tests, `deploy/setup_vm.sh`, `deploy/deploy.sh`, `deploy/deploy.env.example`, `deploy/Caddyfile`, `deploy/nginx-spr-erp.conf`, `deploy/backup.sh`, `deploy/README.md` | `2026-12-14 10:18 IST` |

---

## Sprint 2 (Priority 2): Inventory, Sales & Document Automation

> **Specs:** [`prd_unit_inventory_matrix.md`](./prd_unit_inventory_matrix.md) · [`unit_inventory_story.md`](./unit_inventory_story.md) · [`prd_cost_sheet_payment_plan.md`](./prd_cost_sheet_payment_plan.md) · [`cost_sheet_payment_plan_story.md`](./cost_sheet_payment_plan_story.md) · [`prd_buyer_collections.md`](./prd_buyer_collections.md) · [`buyer_collections_story.md`](./buyer_collections_story.md) · [`prd_legal_documents.md`](./prd_legal_documents.md) · [`legal_documents_story.md`](./legal_documents_story.md) · [`prd_action_faq.md`](./prd_action_faq.md) · [`faq_story.md`](./faq_story.md) · [`missing_in_faq.md`](./missing_in_faq.md) · [`e2e_test_workflows.md`](./e2e_test_workflows.md)

| ID | Status | Task / Subtask | Commit Title | Deliverables | Completed At |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`[T2.1]`** | `completed` | **Live Interactive Unit Inventory Matrix** | `[T2.1] Live Interactive Unit Inventory Matrix` | Unit master (1–5 BHK & Shops) + real-time color-coded floor grid with anti-double-booking | `2026-12-15 23:18 IST` |
| ↳ `[T2.1.1]` | `completed` | Unit Master Model, CRUD APIs & Hold Auto-Expiry Logic | `[T2.1.1] Unit Master Model, CRUD APIs & Hold Auto-Expiry Logic` | `Unit` model (carpet/super built-up area, facing, rate/sq.ft, PLC, parking, `Available`/`On Hold`/`Booked`/`Sold`, `hold_expires_at`), transactional lock + unit tests | `2026-12-15 23:18 IST` |
| ↳ `[T2.1.2]` | `completed` | Frontend Real-Time Color-Coded Floor Grid UI | `[T2.1.2] Frontend Real-Time Color-Coded Floor Grid UI` | `(loggedIn)/inventory-sales/` floor matrix, hold countdown timer, unit modal, RBAC hiding pricing from `site_engineer` | `2026-12-15 23:18 IST` |
| **`[T2.2]`** | `completed` | **Dynamic Cost Sheet Generator & Payment Plan Engine** | `[T2.2] Dynamic Cost Sheet Generator & Payment Plan Engine` | 1-click Cost Sheet PDFs + Construction-Linked (CLP) & Time-Linked schedules | `2026-12-16 08:04 IST` |
| ↳ `[T2.2.1]` | `completed` | Cost Sheet Pricing Engine & 1-Click Branded PDF Generator | `[T2.2.1] Cost Sheet Pricing Engine & 1-Click Branded PDF Generator` | Base price, negotiated rate/discount, PLC, Parking, Maintenance Deposit, configurable GST, Total Payable + branded PDF endpoint + unit tests | `2026-12-16 08:04 IST` |
| ↳ `[T2.2.2]` | `completed` | Flexible Payment Plans (CLP Tied to Phase 1 Milestones & Time-Linked) | `[T2.2.2] Flexible Payment Plans (CLP Tied to Phase 1 Milestones & Time-Linked)` | `PaymentPlanTemplate` & `UnitPaymentSchedule` tied to Phase 1 `ProjectMilestone` or dates, APIs + unit tests | `2026-12-16 08:04 IST` |
| ↳ `[T2.2.3]` | `completed` | Frontend Cost Sheet Builder & Payment Plan Configurator UI | `[T2.2.3] Frontend Cost Sheet Builder & Payment Plan Configurator UI` | Interactive cost sheet calculator, 1-click PDF download, CLP/Time-Linked plan assignment UI | `2026-12-16 08:04 IST` |
| **`[T2.3]`** | `completed` | **Automated Demand Letters & Buyer Collection Ledger** | `[T2.3] Automated Demand Letters & Buyer Collection Ledger` | Milestone-triggered demand letter PDFs + split-mode collection ledger & numbered receipts | `2026-12-16 08:14 IST` |
| ↳ `[T2.3.1]` | `completed` | Construction-to-Collection Trigger & Payment Demand Letter PDFs | `[T2.3.1] Construction-to-Collection Trigger & Payment Demand Letter PDFs` | Hook on Sprint 1 milestone `100%` completion flagging booked CLP buyers, creating `DemandLetter` records & PDFs + unit tests | `2026-12-16 08:14 IST` |
| ↳ `[T2.3.2]` | `completed` | Buyer KYC, Payment Collection Ledger & Numbered Receipt PDFs | `[T2.3.2] Buyer KYC, Payment Collection Ledger & Numbered Receipt PDFs` | `Buyer` (KYC) & `BuyerPayment` (Cheque, NEFT/RTGS, UPI, Cash splits, sequential receipt #), overdue balance ledger, Receipt PDF + unit tests | `2026-12-16 08:14 IST` |
| ↳ `[T2.3.3]` | `completed` | Frontend Buyer Ledger, Demand Letters & Receipt Collection UI | `[T2.3.3] Frontend Buyer Ledger, Demand Letters & Receipt Collection UI` | `(loggedIn)/collections/` buyer ledger, overdue highlights, demand letters queue, split-mode payment & receipt PDF UI | `2026-12-16 08:14 IST` |
| **`[T2.4]`** | `completed` | **Standard Legal Document Generation (5 Core `.docx` & `.pdf` Templates)** | `[T2.4] Standard Legal Document Generation (5 Core .docx & .pdf Templates)` | Auto-populated Bayana Patra, Allotment Letter, BBA, Bank NOC & Possession Letter | `2026-12-16 08:23 IST` |
| ↳ `[T2.4.1]` | `completed` | `.docx` & `.pdf` Template Engine for 5 Core Legal Documents | `[T2.4.1] .docx & .pdf Template Engine for 5 Core Legal Documents` | `python-docx` + PDF generator auto-filling Buyer KYC, Unit, Cost Sheet & Payments for all 5 legal templates + unit tests | `2026-12-16 08:23 IST` |
| ↳ `[T2.4.2]` | `completed` | Document Generation History APIs & Frontend Legal Document Center | `[T2.4.2] Document Generation History APIs & Frontend Legal Document Center` | `GeneratedDocument` audit table, `.docx`/`.pdf` download APIs, `(loggedIn)/documents/` UI | `2026-12-16 08:23 IST` |
| **`[T2.5]`** | `completed` | **Action-Oriented In-App FAQ & How-To Guide** | `[T2.5] Action-Oriented In-App FAQ & How-To Guide` | Role-aware `/faq` action center with seeded SOP guides, search/module filters, Owner FAQ CRUD & deep-links to target workflows | `2026-12-16 07:46 IST` |
| ↳ `[T2.5.1]` | `completed` | Role-Aware FAQ Content Model, Seed Guides & Searchable APIs | `[T2.5.1] Role-Aware FAQ Content Model, Seed Guides & Searchable APIs` | `FaqItem` model, repo, Alembic migration, idempotent Sprint 1+2 action guide seed, role-filtered `GET /api/v1/faqs` (search/module filters) + Owner-only CRUD + unit tests | `2026-12-16 07:46 IST` |
| ↳ `[T2.5.2]` | `completed` | Frontend Action-Oriented FAQ Center UI (`/faq`) | `[T2.5.2] Frontend Action-Oriented FAQ Center UI (/faq)` | `Help & FAQ` sidebar item in `loggedInShell.tsx`, `(loggedIn)/faq/` searchable accordion cards, module filter chips, deep-link action buttons & Owner edit modal | `2026-12-16 07:46 IST` |
| **`[T2.6]`** | `in progress` | **Sprint 2 FAQ Coverage Expansion & Live UI Label Sync** | `[T2.6] Sprint 2 FAQ Coverage Expansion & Live UI Label Sync` | Backfill missing Sprint 2/dashboard/sales-construction FAQ guides, fix 7 stale UI labels with idempotent seed sync & verify across all 3 roles (per `missing_in_faq.md`) | `-` |
| ↳ `[T2.6.1]` | `in progress` | Add Missing Sprint 2, `accounts_sales` Construction & Dashboard FAQ Guides | `[T2.6.1] Add Missing Sprint 2, accounts_sales Construction & Dashboard FAQ Guides` | Add seeded guides in `backend/app/db/faq_seed_data.py` for `Buyer Collections` (4), `Legal Documents` (3), `Unit Sales` Cost Sheet & Payment Plans (2), `Construction Logs` read-only for `accounts_sales` (1), and `Overview / Dashboard` (2) | `-` |
| ↳ `[T2.6.2]` | `in progress` | Fix 7 Stale UI Instructions & Idempotent Default FAQ Sync | `[T2.6.2] Fix 7 Stale UI Instructions & Idempotent Default FAQ Sync` | Align 7 existing FAQ texts with live UI controls (`Add Staff Member`, `Deactivate`, `Gate GRNs`/`Pending Verify`/`Verify`/`Flag`, `Raise PO`, `Work Orders & Bills`/`Record Payout`, `Supplier Directory`, `Vendor Bills (3-Way Match)`/`Log Vendor Invoice / Advance`) and update `FaqService.ensure_default_faqs()` to sync system-seeded rows (`created_by_user_id IS NULL`) without overwriting Owner SOPs | `-` |
| ↳ `[T2.6.3]` | `in progress` | FAQ Coverage, RBAC & Seed Sync Tests + Live DB Reseed | `[T2.6.3] FAQ Coverage, RBAC & Seed Sync Tests + Live DB Reseed` | Expand `backend/tests/test_faq_service.py` verifying all Sprint 2 modules, `accounts_sales` construction guide, `site_engineer` route isolation, and idempotent seed updates; re-run `python -m app.db.seed` and verify `/faq` chips & search across roles | `-` |

---

## Deferred / Later Phase (Skipped for Now)

| ID | Status | Task / Subtask | Commit Title | Deliverables | Completed At |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`[T3.1]`** | `not picked` | **Mobile OTP Authentication & Automated WhatsApp/SMS Stakeholder Alerts** | `[T3.1] Mobile OTP Authentication & Automated WhatsApp/SMS Stakeholder Alerts` | Deferred per developer instruction | `-` |
| ↳ `[T3.1.1]` | `not picked` | Mobile OTP Login Gateway (WhatsApp Cloud API / MSG91 / Gupshup) | `[T3.1.1] Mobile OTP Login Gateway (WhatsApp Cloud API / MSG91 / Gupshup)` | Pluggable OTP auth flow replacing/augmenting local dev auth | `-` |
| ↳ `[T3.1.2]` | `not picked` | Automated WhatsApp/SMS Alerts (Daily Site Logs, Low Stock, Demand Letters, Receipts) | `[T3.1.2] Automated WhatsApp/SMS Alerts (Daily Site Logs, Low Stock, Demand Letters, Receipts)` | Automated stakeholder notifications to Owner & Buyers | `-` |
| **`[T1.8]`** | `not picked` | **Public SPR Infra Homes Website at Root Path (`/`)** | `[T1.8] Public SPR Infra Homes Website at Root Path (/)` | Deferred per developer instruction (public company website & buyer inquiry capture at `/`) | `-` |
| ↳ `[T1.8.1]` | `not picked` | Public Projects Showcase API & Lead Inquiry Backend | `[T1.8.1] Public Projects Showcase API & Lead Inquiry Backend` | Deferred per developer instruction | `-` |
| ↳ `[T1.8.2]` | `not picked` | Public SPR Infra Homes Website UI (`/`) | `[T1.8.2] Public SPR Infra Homes Website UI (/)` | Deferred per developer instruction | `-` |

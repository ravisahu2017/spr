# SPR Infra Homes — Client-Facing Feature Progress Log

This document tracks completed milestones and delivered business capabilities for the **SPR Infra Homes Real Estate Operations & Sales ERP**.

---

## Sprint 1: Construction & Procurement Management

### Project Kickoff & Execution Blueprint (`2026-11-30`)
- Established the project repository, development standards, and full two-sprint delivery roadmap covering construction tracking, anti-pilferage material inventory, contractor billing, live unit inventory, automated payment demand letters, and legal document generation.

### `[T1.1]` Workspace & Platform Foundation (`2026-11-30 14:32 IST`)
- Provisioned the containerized multi-service environment (PostgreSQL database, FastAPI backend, Next.js web application, and persistent storage for site photos and documents) ready for both local development and Oracle Cloud deployment.
- Established the branded SPR Infra Homes web portal foundation, health diagnostics, and modular backend architecture to support Sprint 1 construction and inventory workflows.

### `[T1.2]` Role-Based Staff Access Control & Portal Sign-In (`2026-11-30 17:55 IST`)
- Implemented secure staff sign-in and strict role-based access control separating **Owner / Super Admin**, **Site Engineer**, and **Accounts & Sales** permissions.
- Enforced data confidentiality rules so Site Engineers cannot access buyer sale prices, payment collections, or owner profit margins, while Accounts & Sales staff cannot alter verified site engineering logs or delete audit trails.
- Delivered an Owner-managed Staff Directory to onboard, assign, and activate/deactivate team members.

### `[T1.3]` Multi-Project Portfolio & Physical Floor Hierarchy (`2026-11-30 18:58 IST`)
- Added centralized multi-project setup for managing concurrent Ghaziabad developments with plot address, area, timeline dates, and project lifecycle status (`Planning`, `Under Construction`, `Completed`).
- Built automatic physical floor hierarchy generation (`Stilt / Basement`, `Ground Floor Shops`, and `Floors 1 to N`) with top-down building stack management.
- Loaded initial master data covering 4 Ghaziabad projects (`SPR Imperial Heights`, `SPR Commercial Square`, `SPR Green Residency`, and `SPR Sapphire Floors`) with 26 configured floor levels.

### `[T1.4]` Floor-Wise Construction Milestone Tracker & Site Photo Logs (`2026-12-01 15:59 IST`)
- Configured 15 standardized construction stages covering project-wide phases (Excavation, Foundation, Plinth Beam, Terrace Waterproofing, Lift, Exterior Paint, Handover) and repeating floor-wise checklists (Columns, Slab, Brickwork, Plastering, Concealed MEP, Tiling, Doors/Windows, Putty & Primer).
- Enabled mobile-first Site Engineer daily logging with completion percentages, daily trade labor headcounts (Masons, Helpers, Electricians, Plumbers), and timestamped site photo uploads.
- Added Owner verification locking so verified 100% milestones cannot be modified without Owner approval, alongside a searchable floor-by-floor progress checklist.

### `[T1.5]` Material Inventory, BOQ Budgets & Anti-Pilferage Control (`2026-12-01 17:30 IST`)
- Set up the standardized 12-item construction Material Master (Cement, TMT Steel by mm, AAC Blocks, Sand, Aggregate, Tiles, Sanitaryware, Paint, Electrical Wires) and project-level BOQ budgets comparing Estimated vs. Actual consumption.
- Implemented the 3-step anti-pilferage stock ledger (`Purchase Order → Gate GRN with mandatory challan/weighbridge slip photo → Daily Consumption`) with live site stock computation (`Total GRN − Total Consumed`) and over-consumption prevention.
- Added automated Low Stock and BOQ Overrun alerts, GRN verification workflow for Accounts & Sales, and automatic rate confidentiality hiding unit costs from Site Engineers.

### `[T1.6]` Contractor Directory, Milestone-Gated Payouts & Vendor Ledger (`2026-12-01 18:38 IST`)
- Built the Contractor & Material Supplier directory capturing PAN, GSTIN, bank account/IFSC details, and agreed work rates.
- Added project-level Work Orders, retention percentage tracking, mobilization advances, and split-mode disbursements (`NEFT/RTGS`, `Cheque`, `UPI`, `Cash`).
- Enforced automated Milestone Verification Gating so contractor milestone tranche bills cannot be approved or paid until the linked floor/project milestone is 100% complete and verified by the Owner.

### `[T1.7]` Executive Phase 1 Owner Dashboard (`2026-12-01 19:06 IST`)
- Launched the Owner-only Executive Dashboard displaying real-time construction completion progress bars across all active Ghaziabad projects.
- Added consolidated Spend vs. Budget tracking combining material procurement expenditure and contractor payouts against BOQ and work-order budgets.
- Surfaced live on-site Cement/Steel/AAC stock alerts, pending contractor bills with milestone gate status, and a cross-project site photo feed with full-size lightbox view.

---

## Sprint 1.1: Dedicated Contractors & Material Vendors Workflow

### `[T1.9]` Separate Contractors & Vendors Tabs and Procurement-to-Pay (`2026-12-11 12:47 IST`)
- Separated site execution contractors (**Contractors** tab: civil, electrical, plumbing, flooring trades, work orders, and milestone-gated payouts) from raw material suppliers (**Vendors** tab: cement, steel, AAC blocks, sand, aggregates).
- Linked Material Purchase Orders directly to registered active suppliers in the Vendor Directory, eliminating unvalidated free-text vendor entries while automatically migrating historical POs.
- Built 3-way matched Vendor Billing (`PO + Verified Gate GRN`) with GST, TDS, debit note, and advance deductions—blocking billing on pending or flagged deliveries and requiring explicit Owner approval before split-mode payouts.
- Delivered the Vendor Payables Ledger tracking PO Value, Verified GRN Value, Invoiced Amount, Paid Amount, Outstanding Dues, and Net Credit Term Overdue Alerts—while preserving strict RBAC hiding supplier rates and payouts from Site Engineers.

---

## Operations: Production & Staging Cloud Readiness

### `[T1.10]` Cloud Deployment, HTTPS Security & Daily Backup Setup (`2026-12-14 10:18 IST`)
- Prepared the SPR Infra Homes ERP for live cloud hosting with hardened production services, encrypted HTTPS single-domain access for mobile site engineers and office staff, and support for large mobile site and GRN photo uploads.
- Locked down database access internally and added secure first-time Owner account onboarding so demo/development passwords are never enabled in live environments.
- Added automated daily backup tooling archiving both project financial/construction records and uploaded site photos with 14-day retention.

---

## Sprint 2: Live Unit Inventory, Sales & Document Automation

### `[T2.1]` Live Interactive Unit Inventory Matrix (`2026-12-15 23:18 IST`)
- Launched the **Unit Sales Matrix** displaying a visual, color-coded floor-by-floor grid (`Available`, `On Hold / Token`, `Booked`, and `Sold / Handed Over`) across all 1–5 BHK residential flats and ground-floor commercial shops.
- Enabled fast unit setup (single unit and batch floor generation) tracking carpet area, super built-up area, facing, base rate per sq.ft, PLC, and parking charges, with instant search and filtering by status, configuration, and facing.
- Added soft **Token Hold** reservations with live countdown timers and automatic expiry so expired holds return to `Available` automatically, alongside anti-double-booking locks preventing two sales staff from reserving or booking the same unit simultaneously.
- Enforced strict role confidentiality so the **Unit Sales Matrix** and all unit pricing and buyer reservation data remain completely hidden from **Site Engineers**.

### `[T2.5]` Action-Oriented In-App Help & FAQ Center (`2026-12-16 07:46 IST`)
- Launched the **Help & FAQ** center inside the staff portal with 26 ready-to-use, step-by-step action guides covering daily construction logs, Gate GRN challan uploads, contractor milestone gates, vendor 3-way billing, unit token holds, and staff onboarding.
- Added instant keyword search, module filter chips, and direct **Go to `<Page>`** buttons so team members can jump straight from an instruction to the screen where the action happens.
- Enforced role-based visibility so **Site Engineers** only see site and material delivery guides—never sales pricing, contractor/vendor payouts, or buyer collection instructions—while allowing **Owners** to add, edit, or deactivate custom company SOP guides anytime.

### `[T2.2]` Dynamic Cost Sheet Generator & Payment Plan Engine (`2026-12-16 08:04 IST`)
- Built an interactive unit **Cost Sheet Calculator** directly inside the **Unit Sales Matrix** computing Base Price from Super Built-Up Area, negotiated rate or special discount, PLC, parking charges, Maintenance Deposit, and configurable GST (`5%` residential, `12%` commercial shops, or `0%` ready-to-move).
- Enabled saving versioned buyer Cost Sheet quotations and generating branded **SPR Infra Homes** PDF Cost Sheets in one click for instant sharing on WhatsApp or at the site office.
- Added reusable **Construction-Linked (CLP)** and **Time-Linked** payment plan templates (pre-loaded with 3 SPR Infra Homes plans and supporting custom 100%-validated plans), automatically binding CLP unit installments to Sprint 1 site and floor construction milestones while keeping all pricing strictly confidential from **Site Engineers**.

### `[T2.3]` Automated Demand Letters & Buyer Collection Ledger (`2026-12-16 08:14 IST`)
- Connected Sprint 1 site progress directly to collections: whenever a construction milestone reaches 100% and is verified by the Owner (or synced via **Buyer Collections**), the ERP automatically flags booked CLP units and generates unique **Payment Demand Letters** with 1-click branded **SPR Infra Homes** PDF download.
- Launched the **Buyer Collections** portal (`/collections`) with full **Buyer & Co-Applicant KYC** management (PAN, Aadhaar last-4, address, contact details) linked directly to booked units.
- Enabled split-mode payment recording (`NEFT/RTGS`, `Cheque`, `UPI`, `Cash`) with overpayment protection, automatic overdue highlights, and sequential numbered **Payment Receipt PDFs** (including Indian Rupees in words), while keeping all collections data strictly restricted from **Site Engineers**.

### `[T2.4]` Standard Legal Document Generation — 5 Core Templates (`2026-12-16 08:23 IST`)
- Launched the **Legal Document Center** (`/documents`) generating both editable Word (`.docx`) and print-ready `.pdf` versions of all 5 core SPR Infra Homes legal templates—**Booking Form & Token Receipt (Bayana Patra)**, **Allotment Letter**, **Builder-Buyer Agreement (BBA)**, **Bank Home Loan NOC**, and **Possession Letter**.
- Connected live Project, Unit, Buyer/Co-Applicant KYC, Cost Sheet, Payment Schedule, and Payment Receipt data into every document so paperwork fills automatically without manual copy-pasting.
- Enforced built-in readiness checks (requiring Buyer KYC, booked unit status for post-token agreements, Lending Bank details for Bank NOCs, and full settlement or Owner override for Possession Letters) alongside a versioned `GeneratedDocument` audit archive, strictly hidden from **Site Engineers**.


### `[T2.6]` Help & FAQ Complete Guide Coverage & Live Control Alignment (`2026-12-16 09:11 IST`)
- Expanded the **Help & FAQ** center to **38 step-by-step action guides** covering every sales and collections workflow, including **Cost Sheet PDFs**, **Payment Plan Templates**, **Buyer KYC**, **Milestone Demand Letters**, **Split-Mode Receipts**, **Legal Document Generation** (all 5 templates), and **Overview Dashboard** navigation—plus a dedicated read-only **Construction Logs** guide for **Accounts & Sales**.
- Updated all existing FAQ instructions to match live button and tab labels across **Material & GRN**, **Contractors**, **Vendors**, and **Staff & Roles**, while ensuring system updates refresh default guides automatically without overwriting custom Owner-authored SOPs.

### `[T2.7]` Public Branded "Coming Soon" Landing Page (`2026-12-16 09:11 IST`)
- Replaced the root homepage (`/`) with a clean, customer-ready **SPR Infra Homes — Ghaziabad** **"Coming Soon"** showcase highlighting our **1–5 BHK residential apartments** and **ground-floor commercial shops**, with a discreet **Staff Portal** sign-in link for internal team members.

### `[T2.8]` Portal-Wide UI Polish, Copy Cleanup & QA Fixes (`2026-12-16 09:11 IST`)
- Integrated **Material Vendor Bills & Payouts** directly into the **Owner Executive Overview** (`Pending Contractor & Vendor Bills` and overall project spend vs. budget) and aligned **Vendors** Purchase Order KPI totals with the supplier payables ledger.
- Added **Edit** and **Activate / Deactivate** controls for both **Execution Contractors** and **Material Suppliers**, plus supplier names in the Gate GRN Purchase Order selector for faster verification at the site gate.
- Improved day-to-day usability across the portal: validation errors now display clearly inside pop-up forms, desktop navigation stays pinned while scrolling, numeric form inputs show explicit field labels, **Projects** supports instant search and status filtering, **Construction Logs** displays full-size site photo previews and clear milestone verification confirmations, and all internal technical terminology was replaced with clear business language.


---

## Sprint 3: Client Feedback & UX Enhancements

### `[T3.1]` Plain-English Industry Glossary & Interactive Tooltips (`2026-12-16 19:01 IST`)
- Added **26 plain-English interactive glossary definitions** explaining construction, procurement, sales, and legal terms (`BOQ`, `PO`, `GRN`, `Challan`, `3-Way Match`, `TDS`, `GST`, `Debit Note`, `Advance Adj.`, `Credit Terms`, `Retention`, `Milestone Gate`, `RA Bill`, `UTR`, `SBA`, `Carpet Area`, `PLC`, `Token Hold`, `CLP`, `KYC`, `Bayana Patra`, `Allotment Letter`, `BBA`, `Bank NOC`, `Possession Letter`).
- Placed clickable/hoverable help icons across **Overview**, **Material & GRN**, **Vendors**, **Contractors**, **Unit Sales Matrix** (and Cost Sheet / Payment Plan modals), **Buyer Collections**, and **Legal Documents** so field engineers, sales staff, and management can check term meanings on desktop or mobile tap without leaving the screen.

### `[T3.2]` Unified Active Project Switcher in Sidebar & Mobile Header (`2026-12-16 19:01 IST`)
- Moved project selection into a single persistent **Active Project** switcher inside the left navigation sidebar (on desktop) and top header (on mobile), remembering the chosen project seamlessly as team members move between **Construction Logs**, **Material & GRN**, **Contractors**, **Vendors**, **Unit Sales Matrix**, **Buyer Collections**, and **Legal Documents**.
- Organized the left sidebar cleanly into portfolio views (**Overview**, **Projects**), a unified project workspace container (**Active Project** + project-dependent workflows), and bottom admin/support links (**Staff & Roles**, **Help & FAQ**) right above the signed-in user's name.

### `[T3.3]` Owner Master Data & Configurable Dropdown Settings (`2026-12-16 19:39 IST`)
- Launched an Owner-only **Master Data** control center (`/masters`) allowing management to add, edit, reorder, or safely deactivate construction **Materials** (codes, units, reorder thresholds), **Construction Stages**, and all 8 business dropdown lists (**Contractor Trades**, **Unit Configurations**, **Unit Facings**, **Payment Modes**, **Token Hold Durations**, **GST Slabs**, **Material Categories**, and **Units of Measure**) without developer changes.
- Connected every Purchase Order, GRN, BOQ, Contractor, Vendor, Unit Sales, Cost Sheet, and Buyer Collections dropdown directly to these live master lists so updates take effect immediately across the portal.

### `[T3.4]` Help & FAQ Update for New Navigation, Tooltips & Master Data (`2026-12-16 19:46 IST`)
- Updated the **Help & FAQ** center with dedicated action guides for the **Active Project Switcher**, **Interactive Glossary Tooltips**, and the Owner-only **Master Data** center (`/masters`), and aligned existing guide steps with the new unified sidebar switcher while preserving strict role visibility.


---

## Sprint 4: Central Notification Hub (WhatsApp & SMS)

### `[T4.1]` Central Notification Hub & 1-Click ERP Sharing (`2026-12-17 15:30 IST`)
- Launched the **Notifications** center (`/notifications`) providing a searchable **Delivery Audit Log**, 1-click **Resend**, and Owner-configurable **Rules & Channel Settings** across **31 standardized operational and sales events**.
- Added 3 delivery modes—**SPR WhatsApp (with automatic SMS fallback)**, **Portal User's WhatsApp** (opens a pre-filled WhatsApp message at zero API cost for internal coordination), and **Direct SMS**—alongside **Notify / Share** buttons across Cost Sheets, Demand Letters, Payment Receipts, Legal Documents, Purchase Orders, Gate GRNs, Construction Milestones, Contractor/Vendor Bills & Payouts, and Staff Onboarding.
- Connected automatic event triggers when milestones reach 100% or are verified, when a unit is placed on Token Hold, and when Demand Letters or Payment Receipts are issued, while keeping financial figures masked from Site Engineers.

### `[T4.2]` Project Owner Role & Internal Recipient Targeting (`2026-12-17 15:30 IST`)
- Added the **Project Owner** staff role (`Staff & Roles` `/users`), scoped to assigned projects, so project leads can oversee approvals, progress verification, and operations on their assigned developments.
- Enabled team members and Owner notification rules to target specific internal roles (**Owner**, **Accounts Member**, **Project Owner**, or **Site Engineer**) for internal updates, automatically falling back to the primary **Owner** whenever a project does not yet have a dedicated Project Owner assigned.

### `[T4.3]` Strict Official Channel Policy for Customer Communications (`2026-12-17 15:30 IST`)
- Enforced official-only communication rules for all buyer and prospect messages (Cost Sheets, Token Holds, Bookings, Demand Letters, Payment Receipts, Legal Documents, and custom Sales updates) so customer outreach goes strictly through **Official SPR WhatsApp (+ SMS fallback)** or **Direct SMS**, preventing personal WhatsApp sends to real buyers.


---

## Sprint 5: Staff Access & UX Improvements

### `[T5.1]` Edit Access of Existing Staff Accounts (`2026-12-20 21:22 IST`)
- Added **Edit Access** directly inside **Staff & Roles** (`/users`), allowing the Owner to promote or change any staff member's **Role** (`Owner`, `Project Owner`, `Site Engineer`, `Accounts & Sales`), update their **Assigned Projects**, toggle **Active / Inactive** status, edit name/email, or reset their password without recreating accounts or losing historical records.
- Automatically enforces at least one active Owner and at least one assigned project for Project Owners, and signs out a staff member's old sessions immediately whenever their role, assigned projects, password, or active status changes.

### `[T5.2]` Cleaner Currency & Quantity Input Controls (`2026-12-20 21:22 IST`)
- Removed distracting up/down spinner arrows and accidental mouse-wheel value changes on all rupee amount, rate, tax, discount, retention, and payout fields across **Material & GRN**, **Vendors**, **Contractors**, **Unit Sales Matrix**, **Cost Sheets**, and **Buyer Collections**.
- Updated quantity steppers (**BOQ Estimates**, **Reorder Thresholds**, **PO Quantities**, **Gate GRN Quantities**, **Daily Consumption**, and **Vendor Bill Quantities**) to increment/decrement cleanly by `1` instead of `0.01`.

### `[T5.4]` Multi-Item Purchase Orders (`2026-12-20 22:30 IST`)
- Upgraded **Raise PO** in **Material & GRN** (`/inventory`) so procurement teams can include multiple materials in a single **Purchase Order** with per-item quantities, unit rates, subtotals, and a live PO Grand Total.
- Updated **Gate GRN** receiving so selecting a multi-item PO automatically filters the material selector to only the materials ordered on that PO, tracks received vs. ordered quantities per line item, and marks the PO as **Received** only when every line item is fulfilled.
- Connected multi-item POs seamlessly with **Vendors** (`/vendors`) 3-way matched billing and the **Payables Ledger** so vendor invoices automatically pick up each material's exact PO rate and calculate supplier payables accurately while keeping rates hidden from Site Engineers.

### `[T5.5]` Full-Site Visual, Mobile & Accessibility Polish (`2026-12-20 23:36 IST`)
- Aligned form fields and labels evenly across **Projects**, **Material & GRN** (`Raise PO`, `Gate GRN`, `Log Usage`), **Construction Logs**, **Cost Sheets**, and **Legal Documents**, and cleaned up numeric fields, icons, and helper text across the portal.
- Improved mobile and tablet responsiveness across **Overview Dashboard**, **Contractors**, **Vendors** (`Supplier Directory`), **Unit Sales Matrix**, **Buyer Collections**, **Notifications**, and **Master Data** so cards, action buttons, and multi-field forms fit cleanly on phones (`390px`) and desktops alike without horizontal scrolling or clipped text.
- Standardized accessibility attributes (`role="dialog"` and form field labels) across every modal dialog in the ERP and verified the entire application end-to-end across Owner, Site Engineer, and Accounts & Sales workflows.

### `[T5.6]` High-Contrast Executive Theme & Highlighted Financial KPIs (`2026-12-21 07:53 IST`)
- Introduced a distinctive **Warm Charcoal & Burnt Terracotta** ERP theme with a dark charcoal navigation sidebar, terracotta active highlights, and a warm light workspace so SPR Infra Homes has its own unmistakable visual identity.
- Upgraded key financial numbers (**Spend vs. Budget**, **PO Value**, **Verified GRN Value**, **Outstanding Payables**, **Total Receivable**, **Total Collected**, **Pending Balance**, and **Booked / Sold Value**) into bold, color-coded hero metric cards alongside soft-tinted alert cards (**Low Stock**, **BOQ Overruns**, **Pending / Overdue Bills**) so critical figures stand out at a glance.
- Added solid dark charcoal table headers and crisp aligned currency figures across **Overview**, **Material & GRN**, **Contractors**, **Vendors**, **Unit Sales Matrix**, **Buyer Collections**, **Legal Documents**, and **Notifications** on both desktop and mobile screens.

### `[T5.7]` Clear Visual Separation of Tabs, Filters & Action Buttons (`2026-12-21 08:14 IST`)
- Replaced button-style section tabs with a clean horizontal **underline tab bar** (with terracotta active highlight and item counts) across **Material & GRN**, **Contractors**, **Vendors**, **Buyer Collections**, and **Notifications** so switching views never looks like triggering an action.
- Moved primary action buttons (**Set BOQ**, **Raise PO**, **Record Gate GRN**, **Log Usage**, **Add Contractor**, **Issue Work Order**, **Draft Bill / Advance**) cleanly into the page header so they stay clearly separated from view tabs on mobile phones and desktops.
- Updated status filters in **Unit Sales Matrix** and the **Active Project** switcher into recessed segmented filter chips so filter toggles are visually distinct from both navigation tabs and action buttons.

### `[T5.8]` Simple Indian English Language & Clear Help Guides (`2026-12-21 08:30 IST`)
- Updated menu names, page headings, tabs, and action buttons into everyday simple English built for Indian site & accounts teams—such as **Daily Site Work**, **Site Material & Stock**, **Material Received at Gate**, **Order Material (PO)**, **Material Suppliers**, **Flats & Shops**, **Buyer Payments**, **Payment Reminders**, **WhatsApp & SMS**, **Settings & Lists**, and **Help & Guide**.
- Rewrote every `?` hover/tap tooltip explanation across the ERP into short, plain 1-line explanations (covering terms like BOQ, PO, GRN, Security Hold / Retention, Payment Due Days, Total Area, and Location Charge), while keeping standard formal real-estate wording intact inside printed buyer and bank PDF/Word documents.
- Synced the entire **Help & Guide** (`/faq`) section with the simplified labels and removed older technical wording so site engineers, accounts staff, and the Owner can follow step-by-step instructions effortlessly.

### `[T5.10]` Plain-English Help Tooltips on All 20 Summary Number Tiles (`2026-12-21 11:34 IST`)
- Added a hover/tap `?` help icon to every single summary metric card across **Owner Home**, **Site Material & Stock**, **Contractors**, **Material Suppliers**, and **Buyer Payments** (20 tiles in total).
- Each tooltip explains in simple, everyday English exactly what the number includes and how it is calculated (such as **Average Site Work Done**, **Money Spent vs. Budget**, **Unpaid Bills**, **Approved Gate Stock**, **Security Hold**, and **Balance Left**) on both desktop and mobile screens.

### `[T5.9]` Quick "Edit List" Shortcuts to Settings for Owner (`2026-12-22 11:52 IST`)
- Added clean Owner-only **Edit list** links directly next to every configurable dropdown and stage list across the portal (**Materials**, **Work Stages**, **Contractor Work Types**, **Payment Modes**, **Flat/Shop Types**, **Facings**, **Token Hold Hours**, and **GST Rates**), jumping straight to the exact tab inside **Settings & Lists**.

### `[T5.11]` Cleaner Contractor & Supplier Lists (Hide Deactivated by Default) (`2026-12-22 11:52 IST`)
- Deactivated contractors and material suppliers are now hidden from the active **Contractor List** and **Supplier List** by default so daily views stay uncluttered, with a compact **`Show deactivated (N)` / `Hide deactivated`** button in the header whenever you need to view or reactivate older records.

### `[T5.12]` Strict Mobile Number, PAN, GSTIN & ID Validation (`2026-12-22 11:52 IST`)
- Added automatic format checks across all staff, contractor, supplier, buyer, and messaging forms so invalid 10-digit Indian mobile numbers, email addresses, PAN, GSTIN, Bank IFSC codes, Aadhaar last-4 digits, or blank required names are caught immediately with clear messages before saving.

### `[T5.13]` Reference Unit Price Estimates on Materials Catalog (`2026-12-22 11:52 IST`)
- Added an optional **Reference Unit Price (₹)** column in **Settings & Lists → Materials List** so the Owner can keep a handy lumpsum rate estimate per material (hidden from Site Engineers).
- When setting a **Material Budget (BOQ)** or raising a **Material Order (PO)**, the saved reference price appears as a subtle 1-click hint to fill the rate faster.

### `[T5.14]` Work-Order-Grouped Contractor Bills View (`2026-12-22 11:52 IST`)
- Organized **Contractors → Work Orders & Bills** into clean collapsible **Work Order** cards so every contractor's bills, advances, approvals, and payouts sit directly inside their matching Work Order—with **Expand / Collapse All** and a 1-click **`+ Add Bill`** button on each Work Order.

### `[T5.15]` One-Step Owner "Approve & Raise Bill" on Gate Entries (`2026-12-22 11:52 IST`)
- Added an Owner-only **`Approve & Raise Bill`** button on pending PO-linked deliveries in **Site Material & Stock → Gate Received (GRN)** so the Owner can verify the truck gate slip and immediately raise (and optionally pre-approve) the 3-way matched Supplier Bill in **Material Suppliers** in a single step, pre-filled with the challan number and PO amount.

### `[T5.16]` Multi-Project Payment Approvals & Consolidated Cheque Payouts (`2026-12-22 12:33 IST`)
- Added a dedicated **Payment Approvals** (`/approvals`) desk strictly for **Owners** and **Project Owners** (hidden from **Accounts & Sales** and **Site Engineers**) to review pending contractor and supplier bills across multiple selected projects in one place.
- Supports selecting multiple bills for **Batch Approval** (with automatic stage-gate and gate-slip checks) and issuing a single **Consolidated Cheque / UTR Payout** covering multiple approved bills for the same contractor or material supplier.

### `[T5.17]` Accounts & Sales "Approve & Raise Bill" on Gate Entries (`2026-12-22 12:33 IST`)
- Enabled the one-step **`Approve & Raise Bill`** workflow on pending PO-linked deliveries in **Site Material & Stock → Gate Received (GRN)** for **Accounts & Sales** and **Project Owners** (on assigned projects).
- When raised by **Accounts & Sales**, the Supplier Bill is automatically created in **Pending Approval** status (ready for Owner / Project Owner sign-off in **Material Suppliers** or **Payment Approvals**), while **Site Engineers** remain restricted from billing actions.

### `[T5.18]` Bulk Excel/CSV Download & Upload for Materials, Suppliers & Contractors (`2026-12-26 10:13 IST`)
- Added **`Download CSV`** and **`Upload CSV`** actions in **Settings → Materials List** (Owner only), **Material Suppliers → Supplier List**, and **Contractors → Contractor List** so teams can export existing catalogs or bulk-import new/updated entries directly from Excel/Google Sheets.
- Includes a downloadable CSV template, an optional **Update existing records** mode, and clear row-by-row validation feedback (checking 10-digit mobile numbers, PAN, GSTIN, IFSC, and valid categories/units) while automatically generating missing material codes.

### `[T5.19]` Bulk CSV Download & Upload for Supplier Bills & Contractor Bills (`2026-12-26 13:09 IST`)
- Added **`Download CSV`** and **`Upload CSV`** actions inside **Material Suppliers → Bills (Order + Gate Check)** and **Contractors → Work Orders & Bills**, enabling teams to export project bills to Excel/CSV or bulk-upload new bills using a downloadable sample template.
- Uploaded bills strictly enforce PO + Verified Gate Slip (GRN) matching and Work Order retention rules, always enter in **Pending Approval** status for Owner/Project Owner sign-off, and safely skip already-existing bill numbers on re-upload.

### `[T5.20]` Opening Balance & 1-Click Chronological Party Ledger Download (`2026-12-26 13:09 IST`)
- Added per-party **Opening Balance (`₹`)**, **As-Of Date**, and **Notes** fields for both **Material Suppliers** and **Contractors** (supporting carried-forward payable balances or negative opening advances) so the ERP reflects true real-world dues from Day 1 without re-entering old historical bills.
- Added **`Download Summary CSV`** on the Supplier Balances & Contractor Balances tabs and per-party **`Ledger`** buttons that export a complete chronological Excel-ready statement (`Opening Balance` → chronological `Bills (Debit)` & `Payments (Credit)` with live `Running Balance` → `Closing Balance`).

### `[T5.21]` Date Range Filters on Bills & Date-Filtered CSV Exports (`2026-12-26 13:09 IST`)
- Added **`From Date`** and **`To Date`** selectors (with a **`Clear Dates`** button) on both **Material Suppliers → Bills** and **Contractors → Work Orders & Bills**, filtering displayed bills and scoping **`Download CSV`** exports to only the bills within the chosen date range.

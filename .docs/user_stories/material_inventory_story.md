# Material Inventory & Anti-Pilferage User Stories (`material_inventory_story.md`)

Domain: **Material Master, BOQ Budgets & 3-Step Anti-Pilferage Stock Control** (`/inventory`).  
Primary Roles: **Owner / Super Admin**, **Site Engineer** (GRN & Consumption; no unit rates), **Accounts & Sales** (BOQ, POs, GRN verification).

---

### `INV-1`: Standardized Construction Material Catalog
**As an** Owner or Accounts & Sales team member,  
**I want** a standardized Material Master (Cement, TMT Steel by mm, AAC Blocks, Sand, Aggregate, Tiles, Sanitaryware, Paint, Wires) with units and default reorder levels,  
**So that** procurement, gate receipts, and BOQ budgets use consistent item definitions across all projects.

---

### `INV-2`: Project BOQ Budgets (Estimated vs. Actual)
**As an** Owner or Accounts & Sales team member,  
**I want** to configure project-level BOQ budgets (estimated quantity, estimated unit rate, low-stock threshold) per material and compare Estimated vs. Actual consumed quantities,  
**So that** material overruns are detected early before eroding project profit margins.

---

### `INV-3`: Supplier Purchase Order (PO) Issuance with Rate Confidentiality
**As an** Owner or Accounts & Sales team member,  
**I want** to raise Material Purchase Orders linked to registered Vendors with ordered quantity, unit rate, and expected delivery date—while redacting unit rates whenever a `Site Engineer` views POs,  
**So that** site engineers know what deliveries to expect without seeing negotiated supplier prices.

---

### `INV-4`: Gate Receipt (GRN) with Mandatory Challan/Weighbridge Photo
**As a** Site Engineer,  
**I want** to log every incoming material delivery against its PO with received quantity, challan number, vehicle number, and a mandatory gate challan/weighbridge slip photo,  
**So that** no stock enters the ledger without physical photo proof at the site gate.

---

### `INV-5`: Accounts GRN Verification & Discrepancy Flagging
**As an** Owner or Accounts & Sales team member,  
**I want** to inspect each GRN's challan photo and mark it `Verified` or `Flagged` (for short supply or damaged goods),  
**So that** only verified deliveries qualify for 3-way matched vendor billing.

---

### `INV-6`: Daily Material Consumption & Anti-Pilferage Stock Guard
**As a** Site Engineer,  
**I want** to log daily material consumption per floor/purpose while the system computes live site stock (`Total GRN − Total Consumed`) and blocks consumption exceeding available stock,  
**So that** inventory balances stay accurate and unexplained material leakage is caught immediately.

---

### `INV-7`: Automated Low-Stock & BOQ Overrun Alerts
**As an** Owner or Accounts & Sales team member,  
**I want** automatic Low Stock and BOQ Overrun alerts surfaced on the inventory board and Owner Dashboard,  
**So that** procurement reorders happen before site work stalls and excess consumption is investigated promptly.

---

### `INV-8`: Multi-Item Purchase Orders & Line-Level Fulfillment (`[T5.4]`)
**As an** Owner, Project Owner, or Accounts & Sales team member,  
**I want** to add multiple material line items (each with its own material, ordered quantity, and unit rate) inside a single Purchase Order—and have Gate GRN recording, PO status (`ordered` / `partially_received` / `received`), 3-way matched Vendor Billing, and Payables totals track accurately per line item while still hiding rates and totals from `Site Engineer`,  
**So that** a single supplier order for Cement + Steel + Aggregates does not require raising separate POs.

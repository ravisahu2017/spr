# Vendor User Stories (`vendor_story.md`)

Domain: **Material Vendors / Suppliers** (Cement, TMT Steel, AAC Blocks, Sand, Aggregate, Tiles, Sanitaryware, Paint, Electrical Wires).  
Primary Roles: **Owner / Super Admin**, **Accounts & Sales**, **Site Engineer** (gate receipt/GRN logging only; no rate or payment visibility).

---

### `VS-1`: Material Vendor Directory & Supply Profile
**As an** Owner or Accounts & Sales team member,  
**I want** a dedicated Vendors directory to onboard and manage material suppliers with their GSTIN, PAN, bank/IFSC details, payment credit terms, and supplied material categories,  
**So that** procurement and accounts payable workflows operate independently from site labor contractors.

---

### `VS-2`: Vendor-Linked Purchase Order (PO) Issuance
**As an** Owner or Accounts & Sales team member,  
**I want** to select a registered Vendor from the Vendors directory when creating a Purchase Order (instead of typing a free-text vendor name),  
**So that** every PO, ordered quantity, and agreed unit rate is cleanly tracked against a single vendor profile.

---

### `VS-3`: Gate Receipt (GRN) Logging & Verification
**As a** Site Engineer and Accounts & Sales team member,  
**I want** the Site Engineer to log incoming material deliveries against a Vendor PO with mandatory challan/weighbridge photos, and Accounts & Sales to verify or flag each GRN,  
**So that** only physically verified material quantities enter live site stock and qualify for vendor payment.

---

### `VS-4`: 3-Way Matched Vendor Invoice / Bill Recording
**As an** Accounts & Sales team member,  
**I want** to record a vendor's tax invoice against a Purchase Order and its Verified GRN(s), capturing GST, TDS/debit notes, and checking invoiced quantity against verified received quantity,  
**So that** SPR Infra Homes never pays for short-supplied, damaged, or unverified material deliveries.

---

### `VS-5`: Owner Approval for Vendor Bills & PO Advances
**As an** Owner / Super Admin,  
**I want** to review and approve or reject pending vendor bills (and PO advance requests) before disbursement,  
**So that** material spend has explicit Owner sign-off and disputes on flagged GRNs are resolved before payment.

---

### `VS-6`: Vendor Payment Disbursements & Credit Term Tracking
**As an** Owner or Accounts & Sales team member,  
**I want** to record split-mode payments (`NEFT/RTGS`, `Cheque`, `UPI`, `Cash`) against approved vendor invoices and track invoice due dates based on vendor credit terms,  
**So that** supplier dues are settled on time without duplicate or excess payments.

---

### `VS-7`: Vendor Payables Ledger & RBAC Confidentiality
**As an** Owner or Accounts & Sales team member,  
**I want** a Vendor Ledger showing Total PO Value, Verified Received (GRN) Value, Invoiced Amount, Paid Amount, and Outstanding Payable—while preventing Site Engineers from viewing unit rates, bills, or vendor payouts,  
**So that** procurement accountability and pricing confidentiality are enforced across teams.

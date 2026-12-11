# Contractor User Stories (`contractor_story.md`)

Domain: **Site Execution & Labor Contractors** (Civil, Electrical, Plumbing, Flooring, Waterproofing, Finishing, Other Trades).  
Primary Roles: **Owner / Super Admin**, **Accounts & Sales**, **Site Engineer** (execution & milestone logging only; no financial visibility).

---

### `CS-1`: Contractor Directory & Trade Onboarding
**As an** Owner or Accounts & Sales team member,  
**I want** to register and maintain labor/execution contractors separately from material suppliers with their trade, PAN, GSTIN, bank/IFSC details, and agreed work rates,  
**So that** site work orders and payouts are linked to verified trade contractors without mixing in raw material vendors.

---

### `CS-2`: Project Work Order Issuance
**As an** Owner or Accounts & Sales team member,  
**I want** to issue a project-specific Work Order (`ContractorWorkOrder`) to a registered contractor specifying the scope of work, total contract amount, and retention percentage,  
**So that** all contractor billing is governed by an agreed contract cap and retention policy.

---

### `CS-3`: Milestone-Gated Tranche Billing
**As an** Accounts & Sales team member,  
**I want** to raise a Milestone Tranche bill linked to a specific project or floor construction milestone,  
**So that** contractor payouts are tied directly to physical construction progress on site.

---

### `CS-4`: Mobilization Advances, Retention & Final Settlement
**As an** Owner or Accounts & Sales team member,  
**I want** to record Mobilization Advance bills, Final Settlement bills, and Retention Release bills with automatic deduction of retention held and advance adjustments,  
**So that** net payable amounts accurately reflect held security retention and previously paid advances.

---

### `CS-5`: Owner Approval & Milestone Verification Gate
**As an** Owner / Super Admin,  
**I want** the system to block approval of any milestone tranche bill unless the linked construction milestone is 100% complete and Owner-verified,  
**So that** contractors are never paid early for incomplete or unverified floor/stage work.

---

### `CS-6`: Split-Mode Contractor Disbursements
**As an** Owner or Accounts & Sales team member,  
**I want** to record partial or full payments (`NEFT/RTGS`, `Cheque`, `UPI`, `Cash`) with transaction reference numbers against approved contractor bills,  
**So that** every rupee disbursed is traceable to an approved bill and work order.

---

### `CS-7`: Contractor Ledger & RBAC Confidentiality
**As an** Owner or Accounts & Sales team member,  
**I want** a project-level Contractor Ledger showing Contract Value, Gross Billed, Retention Held, Advances, Total Paid, and Net Balance Due—while hiding all contractor rates, bills, and payments from Site Engineers,  
**So that** financial data stays confidential and project contractor liabilities are clear at a glance.

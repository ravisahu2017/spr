# Cost Sheet & Payment Plan User Stories (`cost_sheet_payment_plan_story.md`)

Domain: **Dynamic Cost Sheet Pricing, Branded PDF Quotes & Flexible Payment Schedules** (Construction-Linked CLP & Time-Linked Plans).  
Primary Roles: **Owner / Super Admin**, **Accounts & Sales** *(strictly hidden from **Site Engineer** per RBAC confidentiality rules)*.

---

### `CSH-1`: Dynamic Unit Cost Sheet Builder
**As an** Owner or Accounts & Sales team member,  
**I want** to calculate a complete unit Cost Sheet starting from the unit's Super Built-Up Area and base rate—applying any negotiated rate or discount, PLC, Parking charges, Maintenance Deposit, and configurable GST %—to compute the exact Total Payable,  
**So that** I can give buyers transparent, error-free price quotes in seconds during site visits or negotiations.

---

### `CSH-2`: 1-Click Branded Cost Sheet PDF Export
**As an** Owner or Accounts & Sales team member,  
**I want** to save a versioned Cost Sheet quote for a unit/prospect and download a clean, branded **SPR Infra Homes** PDF Cost Sheet in one click,  
**So that** I can immediately share a professional itemized quote over WhatsApp or print it at the site office.

---

### `CSH-3`: Reusable Payment Plan Templates (CLP & Time-Linked)
**As an** Owner or Accounts & Sales team member,  
**I want** to manage reusable **Construction-Linked Payment (CLP)** plan templates (mapping installment percentages to Sprint 1 `ConstructionStage` milestones like *Plinth Beam*, *1st Floor Slab*, *Brickwork*, *Handover*) and **Time-Linked** plan templates (fixed day offsets from booking),  
**So that** every buyer's payment schedule follows standardized SPR Infra Homes collection terms where total installments always sum to 100%.

---

### `CSH-4`: Unit Payment Schedule Assignment & Milestone Linkage
**As an** Owner or Accounts & Sales team member,  
**I want** to assign a CLP or Time-Linked payment plan to a unit (bound to its Cost Sheet Total Payable), automatically resolving each CLP installment to the unit's actual Sprint 1 `ProjectMilestone` (project-wide or floor-specific) or computing target due dates for Time-Linked installments,  
**So that** installment rupee amounts and milestone triggers are ready for automated Demand Letters in `[T2.3]`.

---

### `CSH-5`: Strict RBAC Isolation from Site Engineers
**As an** Owner / Super Admin,  
**I want** all Cost Sheet pricing, discount negotiations, PDF downloads, and buyer payment plan APIs/UI to be completely hidden from and blocked for `Site Engineer` users,  
**So that** buyer sale prices, negotiated discounts, and collection schedules stay confidential to Owner and Accounts & Sales.

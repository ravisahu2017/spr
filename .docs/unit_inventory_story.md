# Unit Inventory Matrix User Stories (`unit_inventory_story.md`)

Domain: **Live Unit Inventory & Sales Matrix** (1–5 BHK Residential Flats & Ground-Floor Commercial Shops across Ghaziabad projects).  
Primary Roles: **Owner / Super Admin**, **Accounts & Sales** *(strictly hidden from **Site Engineer** per RBAC confidentiality rules)*.

---

### `US-1`: Floor-Wise Unit Master Setup
**As an** Owner / Super Admin or Accounts & Sales team member,  
**I want** to register and configure individual flats and commercial shops mapped to each project's physical `BuildingFloor` (`Ground Shops`, `Floors 1..N`) with unit number, configuration (`1 BHK`–`5 BHK`, `Commercial Shop`), carpet area, super built-up area, facing, rate per sq.ft, PLC, and parking charges,  
**So that** every sellable unit in a development has accurate dimensions, pricing inputs, and floor placement.

---

### `US-2`: Color-Coded Floor-by-Floor Inventory Matrix
**As an** Owner / Super Admin or Accounts & Sales team member,  
**I want** a visual, color-coded floor-by-floor grid stacked top-down (`Available`, `On Hold`, `Booked`, `Sold`) with quick filters by status, unit type, and facing,  
**So that** I can immediately see live availability and unit pricing across an entire building during customer walk-ins or calls.

---

### `US-3`: Soft Token Hold with Auto-Expiry & Countdown
**As an** Accounts & Sales team member or Owner,  
**I want** to place an `Available` unit `On Hold` for a prospective buyer with a configurable expiry window (default e.g. 48 hours, with buyer name/phone and token note) and have the unit automatically revert to `Available` if it is not booked before the hold expires,  
**So that** serious prospects get temporary reservation without units remaining blocked indefinitely by dropped inquiries.

---

### `US-4`: Anti-Double-Booking Protection
**As an** Owner / Super Admin or Accounts & Sales team member,  
**I want** concurrent requests to hold or book the same unit to be serialized using a database row lock,  
**So that** two team members can never simultaneously place holds on or double-book the same flat or shop.

---

### `US-5`: Controlled Unit Lifecycle Transitions & Manual Hold Release
**As an** Owner / Super Admin or Accounts & Sales team member,  
**I want** clear status transitions (`Available → On Hold → Booked → Sold`, direct `Available → Booked`, or manual release `On Hold → Available`) with guardrails preventing unverified edits or deletion of `Booked`/`Sold` units,  
**So that** unit inventory state always reflects real sales commitments accurately.

---

### `US-6`: Strict RBAC Isolation from Site Engineers
**As an** Owner / Super Admin,  
**I want** the Unit Sales Matrix (`/inventory-sales`) and all unit inventory/pricing APIs to be hidden from and inaccessible to `Site Engineer` accounts,  
**So that** unit sale prices, PLC, parking charges, and buyer booking activity remain strictly confidential to Owner and Accounts & Sales.

# Master Data & Configurable Dropdowns User Stories (`master_data_story.md`)

Domain: **Owner Master Data & Dropdown Settings Center** (`/masters` — `[T3.3]`).  
Primary Roles: **Owner / Super Admin** (full CRUD), **All Authenticated Staff** (consume live active options across ERP forms).

---

### `MST-1`: Manage Material Catalog & Construction Stages Without Code Changes
**As an** Owner / Super Admin,  
**I want** to add, edit, reorder, or safely deactivate **Materials** (code, name, category, unit, default reorder level) and **Construction Stages** (name, project/floor scope, sequence order) from **Master Data** (`/masters`),  
**So that** new materials or construction checklist steps can be introduced anytime without developer deployments.

---

### `MST-2`: Centralized DB-Backed Business Dropdown Lists
**As an** Owner / Super Admin,  
**I want** to add, rename, reorder, and deactivate options across all 8 configurable dropdown lists (**Contractor Trades**, **Unit Configurations**, **Unit Facings**, **Payment Modes**, **Token Hold Durations**, **GST Slabs**, **Material Categories**, and **Units of Measure**) stored in PostgreSQL (`master_options`),  
**So that** every dropdown across `/inventory`, `/contractors`, `/vendors`, `/inventory-sales`, `/collections`, and `/construction` reflects SPR Infra Homes' real operating standards immediately.

---

### `MST-3`: Safe Deactivation & Referential Integrity
**As an** Owner / Super Admin,  
**I want** the system to prevent hard-deleting any material, stage, or dropdown option that is already referenced by historical POs, GRNs, units, bills, or milestones (offering safe deactivation instead),  
**So that** historical reports and ledgers never break while retired options disappear from new forms.

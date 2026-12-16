# Construction Milestone Tracker User Stories (`construction_tracker_story.md`)

Domain: **Floor-Wise Construction Milestone Tracker & Mobile Site Engineer Logs** (`/construction`).  
Primary Roles: **Owner / Super Admin**, **Site Engineer**, **Accounts & Sales** (read-only progress visibility).

---

### `CON-1`: Standardized Project & Floor-Wise Construction Checklists
**As an** Owner / Super Admin,  
**I want** every project to initialize with 15 standardized construction stages—covering project-wide phases (Excavation, Foundation, Plinth Beam, Terrace Waterproofing, Lift, Exterior Paint, Handover) and repeating floor-wise checklists (Columns, Slab, Brickwork, Plastering, Concealed MEP, Tiling, Doors/Windows, Putty & Primer),  
**So that** progress is measured consistently across every floor and every Ghaziabad project.

---

### `CON-2`: Mobile-First Daily Progress & Labor Headcount Logging
**As a** Site Engineer,  
**I want** to log daily completion percentages (`0%–100%`) per floor/stage along with trade labor headcounts (Masons, Helpers, Electricians, Plumbers) and notes from my mobile phone,  
**So that** management receives accurate, daily ground-level progress and workforce visibility without WhatsApp clutter.

---

### `CON-3`: Timestamped Site Photo Proof Uploads
**As a** Site Engineer,  
**I want** to attach timestamped site photos to my daily progress logs stored securely behind authenticated media endpoints,  
**So that** the Owner can visually inspect shuttering, casting, brickwork, and finishing quality remotely.

---

### `CON-4`: Owner Milestone Verification & Edit Lock
**As an** Owner / Super Admin,  
**I want** to verify milestones that have reached `100%` completion—locking them so non-Owner staff cannot alter or downgrade verified milestones,  
**So that** verified completion status reliably gates contractor tranche payouts (`[T1.6]`) and buyer demand letters (`[T2.3]`).

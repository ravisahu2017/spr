# UX, Navigation & Usability User Stories (`ux_navigation_story.md`)

Domain: **Cross-Cutting ERP Usability, Navigation, Visual Hierarchy & Glossary** (`[T3.1]`, `[T3.2]`, `[T5.2]`, `[T5.5]`, `[T5.6]`, `[T5.7]`).  
Primary Roles: **Owner / Super Admin**, **Project Owner**, **Site Engineer**, **Accounts & Sales**.

---

### `UX-1`: Plain-English Domain Jargon Glossary & Interactive Tooltips (`[T3.1]`)
**As a** site engineer, sales executive, or manager using the ERP,  
**I want** interactive hover/tap glossary tooltips explaining real-estate, procurement, and legal terms (`BOQ`, `PO`, `GRN`, `Challan`, `3-Way Match`, `TDS`, `GST`, `Debit Note`, `Retention`, `Milestone Gate`, `SBA`, `Carpet Area`, `PLC`, `CLP`, `Token Hold`, `KYC`, `Bayana Patra`, `BBA`, `Bank NOC`, `Possession Letter`),  
**So that** staff can understand every column and form field instantly on desktop or mobile without leaving the page.

---

### `UX-2`: Unified Persistent Active Project Switcher (`[T3.2]`)
**As a** staff member working across multiple modules for the same Ghaziabad project,  
**I want** a single persistent **Active Project** switcher in the sidebar (desktop) and top header (mobile) that remembers my chosen project across **Construction Logs**, **Material & GRN**, **Contractors**, **Vendors**, **Unit Sales Matrix**, **Buyer Collections**, and **Legal Documents**,  
**So that** I select a project once instead of re-selecting it on every screen.

---

### `UX-3`: Clean Currency & Quantity Input Controls (`[T5.2]`)
**As a** staff member entering financial figures and material quantities,  
**I want** browser up/down spinner arrows and accidental mouse-wheel scroll changes removed from all money, rate, tax, and payout inputs, and quantity steppers to increment/decrement by `1` instead of `0.01`,  
**So that** typing rates and adjusting bag/piece quantities is fast and error-free.

---

### `UX-4`: Consistent Form Alignment, Mobile Responsiveness & Accessible Modals (`[T5.5]`)
**As a** staff member using the ERP on either a desktop monitor or a mobile phone (`390px`),  
**I want** multi-column forms with evenly aligned labels and inputs, responsive stacking cards with zero horizontal page overflow, and accessible modal dialogs (`role="dialog"`, clear labels, and clean typography),  
**So that** logging site data, raising multi-item POs, or managing vendors and collections feels clean and effortless on any screen size.

---

### `UX-5`: High-Contrast Executive Theme & 2-Tier KPI Highlight System (`[T5.6]`)
**As an** Owner or Accounts & Sales manager reviewing daily financial numbers,  
**I want** a distinctive high-contrast **Warm Charcoal & Burnt Terracotta** ERP workspace (visually distinct from other portals) with solid color-coded financial hero cards (Emerald, Terracotta, Indigo), soft-tinted alert cards (Rose, Amber, Emerald, Indigo), solid dark charcoal table headers, and bold aligned (`tabular-nums`) currency figures,  
**So that** receivables, collections, payables, PO/GRN totals, and stock alerts stand out immediately at a glance.

---

### `UX-6`: Clear Visual Hierarchy for View Tabs, Filter Chips & Actionable CTAs (`[T5.7]`)
**As a** staff member navigating multi-tab modules on desktop and mobile,  
**I want** section view tabs rendered as a flat horizontal **underline tab bar** (with a terracotta active indicator and item counts), status filters rendered as **recessed segmented chips**, and actionable CTAs placed separately in the **page header**,  
**So that** I can immediately distinguish between switching views, filtering a list, and triggering a data-entry action—especially on mobile screens.

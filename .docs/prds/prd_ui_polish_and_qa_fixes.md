# PRD: UI Polish, User-Facing Copy Cleanup & QA Bug Fixes

**Purpose:**  
Consolidates all UI/UX bugs, internal developer-jargon leaks, and remaining functional gaps identified during QA validation across the SPR Infra Homes ERP (`http://localhost:3000`) so they can be scheduled and resolved cleanly.

---

## 1. Remove Developer & Internal Sprint Jargon from User-Facing UI

End users (Owner, Site Engineers, Accounts & Sales) should never see internal engineering terms (`Sprint 1`, `Sprint 2`, `Phase 1`, `RBAC`, `Docker`, `PostgreSQL`, `Backend API`).

### Acceptance Criteria & Exact Locations

1. **Public Landing Page (`/`) — [`frontend/src/app/page.tsx`](../frontend/src/app/page.tsx)**
   - Replace `"Sprint 1 Foundation · Construction & Procurement Control"` (line 91) with customer/business copy (e.g., `"Construction, Procurement & Sales Operations"`).
   - Remove or gate behind dev-only flag the `"Backend API Docs"` link (`http://localhost:8000/docs`, line 117) and the `"Platform Architecture Status"` card exposing `"Backend API"`, `"PostgreSQL"`, and `"DOCKER VOLUME READY"` (lines 122–146), replacing it with a non-technical operational overview or simple system availability indicator (`"Portal Online"`).

2. **Owner Dashboard (`/dashboard`) — [`frontend/src/components/dashboard/OwnerDashboardClient.tsx`](../frontend/src/components/dashboard/OwnerDashboardClient.tsx)**
   - Replace `"Phase 1 Executive Overview"` (line 71) with `"Executive Overview"`.
   - Replace `"Staff & RBAC"` button label (line 95) with `"Staff & Roles"` (or `"Team & Permissions"`).

3. **Navigation Sidebar & Permissions Matrix — [`loggedInShell.tsx`](../frontend/src/app/(loggedIn)/loggedInShell.tsx), [`dashboard/page.tsx`](../frontend/src/app/(loggedIn)/dashboard/page.tsx)**
   - Rename sidebar item `"Staff & RBAC"` (`loggedInShell.tsx` line 91) to `"Staff & Roles"`.
   - Rename `"Staff Directory & RBAC Administration"` (`dashboard/page.tsx` line 36) to `"Staff Directory & Role Management"`, `"Authenticated Session"` (line 104) to `"Staff Workspace"`, and `"Role Permissions & Data Boundaries"` (line 148) to `"Your Access & Permissions"`.

4. **Unit Sales Matrix & Payment Plan Templates (`/inventory-sales`) — [`UnitSalesMatrixClient.tsx`](../frontend/src/components/units/UnitSalesMatrixClient.tsx), [`PaymentPlanTemplatesModal.tsx`](../frontend/src/components/units/PaymentPlanTemplatesModal.tsx)**
   - Replace `"Sprint 2 · Live Sales Inventory"` (`UnitSalesMatrixClient.tsx` line 484) with `"Live Sales Inventory"`.
   - Replace `"linked to Sprint 1 stages"` (`PaymentPlanTemplatesModal.tsx` line 167) with `"linked to construction milestones"`.

5. **Buyer Collections (`/collections`) — [`CollectionsManagerClient.tsx`](../frontend/src/components/collections/CollectionsManagerClient.tsx)**
   - Replace `"after Sprint 1 construction milestones reach 100% verified"` (line 539) with `"after construction milestones reach 100% and are Owner-verified"`.

6. **FAQ Center & Seed Data (`/faq`) — [`FaqCenterClient.tsx`](../frontend/src/components/faq/FaqCenterClient.tsx), [`backend/app/db/faq_seed_data.py`](../backend/app/db/faq_seed_data.py)**
   - Rename `staff: "Staff & RBAC"` and `"/users"` option label (`FaqCenterClient.tsx` lines 30, 51) to `"Staff & Roles"`.
   - Update `faq_seed_data.py` lines 64, 566, 568, 574, 584, 589 (`"Staff & RBAC"` → `"Staff & Roles"`) and lines 439, 471 (`"Sprint 1 floor milestones"` / `"Sprint 1 floor milestone"` → `"construction floor milestones"` / `"floor milestone"`).
   - Ensure `ensure_default_faqs()` updates or re-syncs modified default FAQ copy in PostgreSQL so existing databases receive the updated wording.

---

## 2. Critical & High UI/Functional Bugs

1. **Modal Validation Errors Hidden Behind Backdrop**
   - **Affected Files:** [`VendorsManagerClient.tsx`](../frontend/src/components/vendors/VendorsManagerClient.tsx#L479-L484), [`ContractorsManagerClient.tsx`](../frontend/src/components/contractors/ContractorsManagerClient.tsx#L375-L380), [`InventoryManagerClient.tsx`](../frontend/src/components/inventory/InventoryManagerClient.tsx#L339-L344), [`ConstructionTrackerClient.tsx`](../frontend/src/components/construction/ConstructionTrackerClient.tsx#L369-L374).
   - **Issue:** Error banners are rendered on the parent page *underneath* the `fixed inset-0 z-50` modal overlay. When an API `400`/`409` error occurs while a modal is open (e.g., submitting a 3-way matched vendor invoice with no GRN selected), the modal stays open and the user sees no error message.
   - **Fix:** Render a dedicated modal-level error alert inside every modal (or split `pageError` vs `modalError` state).

2. **React Hydration Mismatch on `/construction`**
   - **Affected File:** [`ConstructionTrackerClient.tsx`](../frontend/src/components/construction/ConstructionTrackerClient.tsx#L776) (and check [`OwnerDashboardClient.tsx`](../frontend/src/components/dashboard/OwnerDashboardClient.tsx#L479)).
   - **Issue:** `new Date(photo.captured_at).toLocaleString("en-IN")` produces UTC on Node SSR and IST in the browser, causing a React hydration mismatch error on direct page load.
   - **Fix:** Pass `timeZone: "Asia/Kolkata"` explicitly (or format deterministically) and standardize date/time formatting across log headers and photo captions.

3. **Desktop Sidebar Not Sticky & Dev Badge Overlaps `Sign Out`**
   - **Affected File:** [`loggedInShell.tsx`](../frontend/src/app/(loggedIn)/loggedInShell.tsx#L175-L211).
   - **Issue:** `<aside>` stretches with document height, scrolling navigation and `Sign Out` off-screen on long pages and causing the Next.js dev indicator at bottom-left to overlap `Sign Out`.
   - **Fix:** Make the desktop sidebar `lg:sticky lg:top-0 lg:h-screen lg:overflow-y-auto` so navigation and `Sign Out` stay anchored in the viewport.

4. **Missing Edit UI for Contractors & Material Suppliers**
   - **Affected Files:** [`ContractorsManagerClient.tsx`](../frontend/src/components/contractors/ContractorsManagerClient.tsx), [`VendorsManagerClient.tsx`](../frontend/src/components/vendors/VendorsManagerClient.tsx), [`contractorController.ts`](../frontend/src/controllers/contractorController.ts), [`vendorController.ts`](../frontend/src/controllers/vendorController.ts).
   - **Issue:** Backend endpoints `PATCH /api/v1/contractors/vendors/{vendor_id}` and `PATCH /api/v1/vendors/{vendor_id}` exist, and `prd_dedicated_vendors_tab.md` requires editing suppliers, but neither Directory tab has an **Edit** button or modal (nor active/inactive toggle).
   - **Fix:** Add an **Edit** button + modal (and active/inactive toggle) on contractor cards in `/contractors` and supplier cards in `/vendors`.

5. **Site Engineer `Record Gate GRN` PO Dropdown Omits Vendor Name**
   - **Affected File:** [`InventoryManagerClient.tsx`](../frontend/src/components/inventory/InventoryManagerClient.tsx#L949-L952).
   - **Issue:** PO dropdown shows `{p.po_number} · {p.material_name} ({p.ordered_quantity} {p.material_unit})` without `p.vendor_name`, violating `prd_dedicated_vendors_tab.md` AC 6.
   - **Fix:** Include `p.vendor_name` in each PO `<option>` label (`{p.po_number} · {p.vendor_name} · {p.material_name} ...`).

6. **Vendor Payables KPI vs. Ledger Table Mismatch (Non-Supplier POs)**
   - **Affected File:** [`backend/app/services/vendor_service.py`](../backend/app/services/vendor_service.py#L481-L490).
   - **Issue:** `total_po_value` sums all non-cancelled POs even if a legacy PO (`PO-SPR-IH-0003`) references a non-`material_supplier` party, while `vendor_ledger` only includes `material_supplier` rows—making the top `PO Value` KPI disagree with the ledger sum.
   - **Fix:** Filter `total_po_value` / `active_pos_count` consistently with `material_supplier` POs (or ensure all POs link to `material_supplier` records).

---

## 3. Stale Copy, Missing Quick Actions & UX Polish

1. **Stale Pre-Split Contractor/Vendor Copy**
   - [`dashboard/page.tsx`](../frontend/src/app/(loggedIn)/dashboard/page.tsx#L86-L98): For `accounts_sales`, `Contractors & Payouts` description says `"Draft milestone bills & record vendor disbursements"` (should say `"contractor disbursements"`), and quick-action cards omit **Vendors**, **Unit Sales Matrix**, **Buyer Collections**, and **Legal Documents**.
   - [`ContractorsManagerClient.tsx`](../frontend/src/components/contractors/ContractorsManagerClient.tsx#L750-L752): Directory heading still reads `"Contractor & Material Supplier Directory"` — update to `"Execution Contractor Directory"`.

2. **Owner Dashboard Vendor Integration (`/dashboard`)**
   - [`dashboard_service.py`](../backend/app/services/dashboard_service.py) and [`OwnerDashboardClient.tsx`](../frontend/src/components/dashboard/OwnerDashboardClient.tsx) only aggregate `ContractorBills` (`BILL-*`) and contractor payments; add `VendorBills` (`VBILL-*`) and `VendorPayments` (`VPAY-*`) to pending approvals and spend vs. budget totals (or label the card explicitly).

3. **Unlabeled Pre-Filled Numeric Inputs Across Forms & Modals**
   - Add explicit `<label>` elements above numeric inputs in:
     - [`ProjectsManagerClient.tsx`](../frontend/src/components/projects/ProjectsManagerClient.tsx#L203-L231) (`Plot area`, `Upper floors`, `Planned units / floor`)
     - [`ProjectDetailClient.tsx`](../frontend/src/components/projects/ProjectDetailClient.tsx#L283-L307) (`Floor #`, `Display Order`, `Planned Units`)
     - [`InventoryManagerClient.tsx`](../frontend/src/components/inventory/InventoryManagerClient.tsx#L803-L1067) (`Est. Qty`, `Rate ₹`, `Min Alert`, `Qty`, `Recv Qty`, `Qty Used`)
     - [`ContractorsManagerClient.tsx`](../frontend/src/components/contractors/ContractorsManagerClient.tsx#L934-L1072) (`Contract Amount`, `Retention %`, `Gross Amount`, `Advance Adjusted`, `Payment Amount`)
     - [`VendorsManagerClient.tsx`](../frontend/src/components/vendors/VendorsManagerClient.tsx#L868-L1169) (`Credit Terms (Days)`, `Base`, `GST`, `TDS`, `Debit Note`, `Advance Adj`, `Payment Amount`)
   - In [`UsersDirectoryClient.tsx`](../frontend/src/components/users/UsersDirectoryClient.tsx#L128-L135), widen or label the `"Password (6+)"` input so the placeholder isn't clipped to `"Password"`.

4. **Minor Interaction & Accessibility Improvements**
   - **Milestone Verify Feedback (`/construction`):** Add a confirmation prompt or visible success banner when Owner clicks `Verify` so the item doesn't silently vanish under the `"Needs Verification"` filter.
   - **Site Log Photo Lightbox (`/construction`):** Make thumbnails in `"Recent Site Logs & Timestamped Photos"` clickable to open a full-size preview modal (matching `/dashboard`), and add `aria-label="Close"` to the lightbox close button in `OwnerDashboardClient.tsx`.
   - **Projects List Filters (`/projects`):** Add search input and status filter pills (`All`, `Under Construction`, `Planning`, `Completed`).
   - **Accounts & Sales Read-Only Construction FAQ & Banner:** Add an `accounts_sales` FAQ explaining read-only inspection of `/construction` milestones, and show a subtle `"Read-only view"` badge on `/construction` for `accounts_sales`.
   - **Dashboard Permissions Matrix Consistency:** On non-owner `/dashboard` (`dashboard/page.tsx`), align capability labels with actual sidebar access (e.g., `accounts_sales` has read-only Construction Logs access, and all Sprint 2 modules are now live rather than `"Soon"`).

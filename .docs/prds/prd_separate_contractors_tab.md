# PRD: Separate `Contractors` Tab & Execution-Only Scope

**Objective:**  
Isolate labor/execution contractors into a dedicated `Contractors` experience by removing material suppliers (`material_supplier`) from the Contractors tab, directory creation options, and contractor ledger aggregations, ensuring the Contractors module strictly governs Work Orders, Milestone-Gated Bills, Retention, and Contractor Payouts.

**User Stories being improved:**  
- `CS-1`: Contractor Directory & Trade Onboarding (see [contractor_story.md](../user_stories/contractor_story.md))
- `CS-2`: Project Work Order Issuance (see [contractor_story.md](../user_stories/contractor_story.md))
- `CS-7`: Contractor Ledger & RBAC Confidentiality (see [contractor_story.md](../user_stories/contractor_story.md))

**Acceptance Criteria:**

1. **Contractors Tab Excludes Material Suppliers**
   - Given an Owner or Accounts & Sales user is signed in and navigates to the `Contractors` tab (`/contractors`)
   - When the Contractor Directory, Work Orders, Bills, Payments, and Ledger views load
   - Then only parties with execution trade types (`civil_contractor`, `electrical_contractor`, `plumbing_contractor`, `flooring_contractor`, `other`) are listed
   - And records with `vendor_type = material_supplier` are excluded from the Contractors directory, dropdowns, and ledger totals.

2. **Contractor Creation Scoped to Contractor Trades**
   - Given an Owner or Accounts & Sales user clicks "Add Contractor" inside the `Contractors` tab
   - When the creation form opens
   - Then the trade selector only presents contractor trade options (`Civil Contractor`, `Electrical Contractor`, `Plumbing Contractor`, `Flooring Contractor`, `Other`)
   - And `Material Supplier` is no longer selectable in the Contractors tab.

3. **Uninterrupted Work Order & Milestone-Gated Payout Flow**
   - Given a contractor has an active Work Order linked to a project milestone
   - When Accounts & Sales creates a `Milestone Tranche` bill and the Owner attempts to approve it
   - Then the existing 100% completion + Owner verification milestone gate continues to enforce approval blocking until the milestone is verified
   - And retention held, advance adjustments, and split-mode disbursements (`NEFT/RTGS`, `Cheque`, `UPI`, `Cash`) calculate identically to baseline behavior.

4. **RBAC Enforcement Maintained**
   - Given a Site Engineer is signed in
   - When they view the application navigation or attempt to query contractor endpoints
   - Then the `Contractors` tab remains hidden in their navigation shell
   - And API requests to contractor directory, work order, bill, and payment endpoints return `403 Forbidden`.

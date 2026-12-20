# PRD: Dedicated `Vendors` Tab & Procurement-to-Pay Workflow

**Objective:**  
Introduce a dedicated `Vendors` tab in the staff portal for material suppliers (`material_supplier`), link Purchase Orders (`PurchaseOrder`) directly to registered vendor records instead of free-text names, and establish a GRN-gated Vendor Billing, Approval, and Payables Ledger workflow (3-way match: `PO -> Verified GRN -> Vendor Bill -> Payment`).

**User Stories being improved:**  
- `VS-1`: Material Vendor Directory & Supply Profile (see [vendor_story.md](../user_stories/vendor_story.md))
- `VS-2`: Vendor-Linked Purchase Order (PO) Issuance (see [vendor_story.md](../user_stories/vendor_story.md))
- `VS-3`: Gate Receipt (GRN) Logging & Verification (see [vendor_story.md](../user_stories/vendor_story.md))
- `VS-4`: 3-Way Matched Vendor Invoice / Bill Recording (see [vendor_story.md](../user_stories/vendor_story.md))
- `VS-5`: Owner Approval for Vendor Bills & PO Advances (see [vendor_story.md](../user_stories/vendor_story.md))
- `VS-6`: Vendor Payment Disbursements & Credit Term Tracking (see [vendor_story.md](../user_stories/vendor_story.md))
- `VS-7`: Vendor Payables Ledger & RBAC Confidentiality (see [vendor_story.md](../user_stories/vendor_story.md))

**Acceptance Criteria:**

1. **Dedicated `Vendors` Navigation Tab & Supplier Directory**
   - Given an Owner or Accounts & Sales user is signed in
   - When they view the left navigation sidebar
   - Then a dedicated `Vendors` tab (`/vendors`) is displayed separately from `Contractors` (`/contractors`)
   - And opening `/vendors` shows only material suppliers (`material_supplier`) with GSTIN, PAN, bank/IFSC details, credit terms, and supplied material categories
   - And creating or editing a supplier from `/vendors` persists the record without appearing under `/contractors`.

2. **Purchase Orders Linked to Vendor Directory**
   - Given an Owner or Accounts & Sales user raises a new Purchase Order in `Material & GRN` or `Vendors`
   - When selecting the supplier for the PO
   - Then they must select an active Vendor from the `Vendors` directory (`vendor_id` relation) rather than typing an unvalidated `vendor_name`
   - And existing historical POs with text `vendor_name` are cleanly migrated/mapped to matching vendor records without breaking existing PO or GRN history.

3. **3-Way Match Gate on Vendor Bills (PO + Verified GRN)**
   - Given a Purchase Order has associated Gate Receipts (`GoodsReceiptNote`)
   - When Accounts & Sales records a Vendor Invoice / Bill against that PO
   - Then the system only allows linking GRNs whose `verification_status` is `verified`
   - And the system blocks billing quantities that exceed the total verified GRN received quantity for that PO (minus any previously billed quantities)
   - And GRNs in `pending_verification` or `flagged` status cannot be included in an approved payable bill.

4. **Owner Approval & Split-Mode Vendor Disbursements**
   - Given a Vendor Bill is created in `pending_approval` status (or a PO advance request is logged)
   - When the Owner reviews and approves the bill
   - Then Owner or Accounts & Sales can record one or more partial/full payments (`NEFT/RTGS`, `Cheque`, `UPI`, `Cash`) with reference numbers
   - And total paid against a bill cannot exceed the bill's net payable amount.

5. **Vendor Payables Ledger & Due-Date Visibility**
   - Given a project has POs, verified GRNs, vendor bills, and payments
   - When an Owner or Accounts & Sales user views the Vendor Ledger tab
   - Then each vendor row shows Total PO Value, Verified GRN Value, Total Invoiced, Total Paid, Outstanding Payable, and overdue credit-term indicators.

6. **RBAC Confidentiality for Site Engineers**
   - Given a Site Engineer is signed in
   - When they view the navigation shell or log a Gate Receipt (GRN)
   - Then the `Vendors` finance/ledger tab is hidden and vendor financial endpoints return `403 Forbidden`
   - And when logging a GRN against a PO, the Site Engineer can see the Vendor name and ordered material/quantity but never sees PO unit rates, invoice totals, or payment amounts.

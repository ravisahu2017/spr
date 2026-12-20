# PRD: Multi-Item Purchase Orders (`[T5.4]`)

**Objective:**  
Upgrade Material Purchase Orders from single-material orders to **Multi-Item Purchase Orders** (`PurchaseOrder` header + `PurchaseOrderItem` line items) so **Owner**, **Project Owner**, and **Accounts & Sales** can order multiple materials from a registered vendor in one PO—while preserving full backward compatibility with historical POs, updating Gate GRN fulfillment per line item, and computing 3-way matched Vendor Bills & Payables Ledger totals accurately across every line item.

**User Stories being improved:**  
- `INV-3`: Supplier Purchase Order (PO) Issuance with Rate Confidentiality (see [material_inventory_story.md](../user_stories/material_inventory_story.md))
- `INV-8`: Multi-Item Purchase Orders & Line-Level Fulfillment (see [material_inventory_story.md](../user_stories/material_inventory_story.md))
- `VS-2` / `VS-4`: Vendor-Linked PO & 3-Way Matched Vendor Invoicing (see [vendor_story.md](../user_stories/vendor_story.md))

**Acceptance Criteria:**

1. **Multi-Item PO Data Model & Backward-Compatible Migration**
   - Given existing single-item `purchase_orders` rows exist in PostgreSQL
   - When the `purchase_order_items` Alembic migration runs
   - Then every existing PO automatically receives a backfilled `purchase_order_items` row (`purchase_order_id`, `material_id`, `ordered_quantity`, `unit_rate`)
   - And `UniqueConstraint("purchase_order_id", "material_id")` prevents duplicate materials within the same PO.

2. **Raise Multi-Item Purchase Order (API & UI)**
   - Given an Owner, Project Owner, or Accounts & Sales user opens **Material & GRN → Raise PO**
   - When they select a registered Vendor, optional Expected Delivery Date/Notes, and add 1 or more line items (`+ Add Item` / remove row) with Material, Order Qty, and Unit Rate (`₹`)
   - Then the modal displays live line subtotals and PO Grand Total, submits `items[]` to `POST /api/v1/inventory/projects/{id}/pos`, and displays all line items cleanly under the PO record.

3. **Line-Level Gate GRN Fulfillment & PO Status**
   - Given a multi-item PO exists with multiple materials (e.g., Cement + TMT 12mm)
   - When a Site Engineer opens **Record Gate GRN** and selects that PO
   - Then the Material dropdown filters to the materials on that PO (showing ordered vs. already received quantities, with rates & totals hidden from `Site Engineer`)
   - And the PO status transitions to `partially_received` once any line item receives stock, and `received` only when **every** line item on the PO has `received_quantity >= ordered_quantity`.

4. **3-Way Matched Vendor Billing, Payables Ledger & Dashboard Accuracy**
   - Given a multi-item PO has Verified Gate GRNs across different materials
   - When Accounts & Sales logs a Vendor Invoice on `/vendors` or views Vendor Payables / Owner Dashboard
   - Then `total_po_value` equals the sum of `ordered_quantity * unit_rate` across all `purchase_order_items`
   - And each eligible Verified GRN resolves its `po_unit_rate` from the matching `(purchase_order_id, material_id)` line item.

5. **Strict RBAC Rate Confidentiality**
   - Given a `Site Engineer` views `/inventory` or queries `GET /api/v1/inventory/projects/{id}`
   - Then every `PurchaseOrderItem.unit_rate`, line subtotal, and PO grand total is redacted (`null` / hidden in UI).

# PRD: Dynamic Cost Sheet Generator & Payment Plan Engine (`[T2.2]`)

**Objective:**  
Enable **Owner** and **Accounts & Sales** users to build accurate, itemized unit Cost Sheets (Base Price, Negotiated Rate/Discount, PLC, Parking, Maintenance Deposit, configurable GST %, Total Payable), export 1-click branded **SPR Infra Homes** PDF quotes, and assign **Construction-Linked (CLP)** or **Time-Linked** payment schedules directly linked to Sprint 1 `ProjectMilestone` records—while keeping all pricing and schedules strictly hidden from `Site Engineer` users.

**User Stories being improved:**  
- `CSH-1`: Dynamic Unit Cost Sheet Builder (see [cost_sheet_payment_plan_story.md](../user_stories/cost_sheet_payment_plan_story.md))
- `CSH-2`: 1-Click Branded Cost Sheet PDF Export (see [cost_sheet_payment_plan_story.md](../user_stories/cost_sheet_payment_plan_story.md))
- `CSH-3`: Reusable Payment Plan Templates (CLP & Time-Linked) (see [cost_sheet_payment_plan_story.md](../user_stories/cost_sheet_payment_plan_story.md))
- `CSH-4`: Unit Payment Schedule Assignment & Milestone Linkage (see [cost_sheet_payment_plan_story.md](../user_stories/cost_sheet_payment_plan_story.md))
- `CSH-5`: Strict RBAC Isolation from Site Engineers (see [cost_sheet_payment_plan_story.md](../user_stories/cost_sheet_payment_plan_story.md))

**Acceptance Criteria:**

1. **Cost Sheet Pricing Calculation & Persistence**
   - Given an Owner or Accounts & Sales user selects a unit on `/inventory-sales`
   - When they configure a Cost Sheet specifying `negotiated_rate_per_sqft` (or default unit `rate_per_sqft`), `discount_amount`, `plc_amount`, `parking_charges`, `maintenance_deposit`, and configurable `gst_percentage` (e.g., `5%` for residential, `12%` for commercial shops, or `0%` for ready-to-move)
   - Then the system computes:
     - `base_price = super_built_up_area_sqft * effective_rate_per_sqft`
     - `taxable_subtotal = max(0, base_price - discount_amount + plc_amount + parking_charges)`
     - `gst_amount = taxable_subtotal * (gst_percentage / 100)`
     - `total_payable = taxable_subtotal + gst_amount + maintenance_deposit`
   - And persists the Cost Sheet record with prospect/buyer reference and creation metadata.

2. **1-Click Branded PDF Cost Sheet Download**
   - Given a saved Cost Sheet exists for a unit
   - When an Owner or Accounts & Sales user clicks `Download Cost Sheet PDF` (calling `GET /api/v1/sales/cost-sheets/{id}/pdf`)
   - Then the backend returns a valid `application/pdf` file branded for **SPR Infra Homes** containing project details, unit dimensions (carpet & super built-up area, floor, facing), full itemized pricing breakdown, GST, Maintenance Deposit, Total Payable, and (if assigned) the unit's payment schedule table.

3. **Payment Plan Templates (CLP & Time-Linked) Validated to 100%**
   - Given an Owner or Accounts & Sales user creates or uses a `PaymentPlanTemplate` (`clp` or `time_linked`)
   - When defining its installment milestones (each with label, percentage, optional `construction_stage_name` for CLP, or `days_from_booking` for Time-Linked)
   - Then the system validates that installment percentages sum to exactly `100%` (rejecting invalid totals with `400 Bad Request`)
   - And default SPR Infra Homes CLP and Time-Linked templates are seeded idempotently.

4. **Unit Payment Schedule Generation Linked to Sprint 1 Milestones**
   - Given a unit has a Cost Sheet and a selected `PaymentPlanTemplate`
   - When an Owner or Accounts & Sales user assigns the plan to the unit (with optional booking start date for Time-Linked plans)
   - Then the system generates `UnitPaymentSchedule` rows whose rupee amounts sum to the Cost Sheet `total_payable`
   - And for CLP schedules, each installment automatically links to the corresponding Sprint 1 `ProjectMilestone` (matching the unit's floor for floor-level stages like *Slab Casting* / *Brickwork*, or project-wide stage for *Plinth Beam* / *Handover*)
   - And displays whether each linked Sprint 1 milestone is already `100%` complete / verified.

5. **Strict RBAC Isolation from Site Engineers**
   - Given a `Site Engineer` is signed in
   - When they attempt to access any Cost Sheet, PDF download, or Payment Plan API endpoint
   - Then the API returns `403 Forbidden`
   - And no Cost Sheet or Payment Plan UI is exposed to `Site Engineer`.

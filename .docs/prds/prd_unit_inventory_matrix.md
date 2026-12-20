# PRD: Live Interactive Unit Inventory Matrix (`[T2.1]`)

**Objective:**  
Provide **Owner** and **Accounts & Sales** users with a real-time, color-coded floor-by-floor Unit Inventory Matrix (`/inventory-sales`) covering `1–5 BHK` flats and `Commercial Shops`, complete with unit master configuration, transactional anti-double-booking locks, time-bound `On Hold / Token` auto-expiry, and strict RBAC isolation hiding all unit sales/pricing data from `Site Engineer` users.

**User Stories being improved:**  
- `US-1`: Floor-Wise Unit Master Setup (see [unit_inventory_story.md](../user_stories/unit_inventory_story.md))
- `US-2`: Color-Coded Floor-by-Floor Inventory Matrix (see [unit_inventory_story.md](../user_stories/unit_inventory_story.md))
- `US-3`: Soft Token Hold with Auto-Expiry & Countdown (see [unit_inventory_story.md](../user_stories/unit_inventory_story.md))
- `US-4`: Anti-Double-Booking Protection (see [unit_inventory_story.md](../user_stories/unit_inventory_story.md))
- `US-5`: Controlled Unit Lifecycle Transitions & Manual Hold Release (see [unit_inventory_story.md](../user_stories/unit_inventory_story.md))
- `US-6`: Strict RBAC Isolation from Site Engineers (see [unit_inventory_story.md](../user_stories/unit_inventory_story.md))

**Acceptance Criteria:**

1. **Unit Master Creation & Floor Hierarchy Mapping**
   - Given an Owner or Accounts & Sales user selects an active project on `/inventory-sales`
   - When they add a unit (or batch-generate units for a floor) specifying `floor_id`, `unit_number`, `unit_type` (`1_bhk`, `2_bhk`, `3_bhk`, `4_bhk`, `5_bhk`, `shop`), `carpet_area_sqft`, `super_built_up_area_sqft`, `facing`, `rate_per_sqft`, `plc_amount`, and `parking_charges`
   - Then the unit is saved in `available` status mapped to that `BuildingFloor`
   - And duplicate `unit_number` entries within the same project are rejected with `409 Conflict`
   - And residential units cannot be assigned to `stilt_basement` or `terrace` floors.

2. **Color-Coded Floor-by-Floor Grid & Filters**
   - Given a project has floors and units configured
   - When an Owner or Accounts & Sales user opens `/inventory-sales`
   - Then floors render stacked top-down (`Floors N..1`, `Ground Shops`) with each unit card color-coded by status (`Available`, `On Hold`, `Booked`, `Sold`)
   - And the summary strip displays live counts per status (`Available`, `On Hold`, `Booked`, `Sold`)
   - And filtering by status, unit type, or facing updates the visible grid without mutating stored data.

3. **Token Hold Placement, Countdown & Auto-Expiry**
   - Given a unit is currently `available`
   - When an Owner or Accounts & Sales user places the unit `on_hold` with prospect/token details and a hold duration (default 48 hours, or custom expiry timestamp in the future)
   - Then the unit transitions to `on_hold` with `hold_expires_at` recorded and displays a live countdown timer in the floor matrix
   - And if `hold_expires_at` passes without the unit moving to `booked` (or being manually released), any subsequent inventory read or hold/booking attempt automatically reverts the unit back to `available` and clears hold fields.

4. **Transactional Anti-Double-Booking Lock**
   - Given a unit is already `on_hold` (and not expired), `booked`, or `sold`
   - When another user or request attempts to place it `on_hold` or transition it to `booked`
   - Then the backend acquires a row-level database lock (`SELECT ... FOR UPDATE`), validates current status after expiry check, and rejects the conflicting request with `409 Conflict`
   - And no double-hold or double-booking can occur under concurrent requests.

5. **Controlled Lifecycle Transitions & Edit Guardrails**
   - Given a unit exists in the inventory matrix
   - When an Owner or Accounts & Sales user transitions status:
     - `available` -> `on_hold` or `booked` is allowed
     - `on_hold` -> `booked` or manual release to `available` is allowed
     - `booked` -> `sold` (or Owner-only cancellation back to `available`) is allowed
   - Then invalid jumps (e.g., `available` directly to `sold` or modifying/deleting a `booked`/`sold` unit's core pricing/configuration without cancellation) are blocked with `400`/`409`.

6. **Strict RBAC Isolation from Site Engineers**
   - Given a `Site Engineer` user is signed in
   - When they view the application navigation shell
   - Then the `Unit Sales Matrix` (`/inventory-sales`) tab is completely hidden
   - And direct navigation or any API call to unit inventory/sales endpoints returns `403 Forbidden`.

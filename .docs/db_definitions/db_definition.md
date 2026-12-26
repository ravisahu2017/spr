# SPR Infra Homes ERP — Database Definition (`spr_infra_erp`)

**Engine:** PostgreSQL 16 (SQLAlchemy 2.0 ORM + Alembic migrations)  
**Total Tables:** 33  
**Common Columns:** Every table inherits `created_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`) and `updated_at` (`TIMESTAMPTZ NOT NULL DEFAULT now()`) via `TimestampMixin`.

---

## 1. Authentication, RBAC & Global Master Configuration

### `users`
Staff directory and RBAC identity table.
- **PK:** `id` (`INTEGER`, autoincrement)
- **Unique / Indexes:** `phone` (`VARCHAR(20)`, UQ, IX), `role` (`VARCHAR(32)`, IX)
- **Columns:** `full_name` (`VARCHAR(120)`), `email` (`VARCHAR(255)`, nullable), `role` (`owner` | `site_engineer` | `accounts_sales`), `password_hash` (`VARCHAR(255)`), `assigned_project_ids` (`JSON`, default `[]`), `is_active` (`BOOLEAN`, default `true`).

### `user_sessions`
Revocable server-side session tokens (hashed).
- **PK:** `id` (`INTEGER`)
- **FK:** `user_id -> users.id` (`ON DELETE CASCADE`, IX)
- **Unique / Indexes:** `token_hash` (`VARCHAR(64)`, UQ, IX)
- **Columns:** `expires_at` (`TIMESTAMPTZ`), `revoked` (`BOOLEAN`, default `false`).

### `master_options`
Owner-configurable dropdown options across 8 categories (`contractor_trade`, `unit_type`, `unit_facing`, `payment_mode`, `hold_duration`, `gst_slab`, `material_category`, `material_unit`).
- **PK:** `id` (`INTEGER`)
- **Composite Unique:** `uq_master_options_category_code (category, code)`
- **Indexes:** `category`
- **Columns:** `category` (`VARCHAR(40)`), `code` (`VARCHAR(64)`), `label` (`VARCHAR(120)`), `description` (`VARCHAR(255)`, nullable), `sort_order` (`INTEGER`, default `100`), `is_default` (`BOOLEAN`, default `false`), `is_active` (`BOOLEAN`, default `true`).

### `faq_items`
Role-targeted, action-oriented Help & FAQ guides.
- **PK:** `id` (`INTEGER`)
- **FK:** `created_by_user_id -> users.id` (`ON DELETE SET NULL`, nullable — `NULL` identifies system-seeded guides)
- **Unique / Indexes:** `question` (`VARCHAR(255)`, UQ), `module` (`VARCHAR(32)`, IX)
- **Columns:** `answer_summary` (`TEXT`), `steps` (`JSON`), `module` (`projects` | `construction` | `inventory` | `contractors` | `vendors` | `unit_sales` | `collections` | `documents` | `staff` | `account`), `target_roles` (`JSON`), `action_label` (`VARCHAR(80)`), `action_route` (`VARCHAR(120)`), `keywords` (`VARCHAR(255)`), `sort_order` (`INTEGER`), `is_active` (`BOOLEAN`).

---

## 2. Projects & Physical Building Hierarchy

### `projects`
Concurrent Ghaziabad residential/commercial development master records.
- **PK:** `id` (`INTEGER`)
- **Unique / Indexes:** `name` (`VARCHAR(150)`, UQ, IX), `code` (`VARCHAR(32)`, UQ, IX), `status` (`VARCHAR(32)`, IX)
- **Columns:** `plot_address` (`VARCHAR(500)`), `total_plot_area_sqft` (`FLOAT`), `total_floors` (`INTEGER`), `start_date` (`DATE`), `target_completion_date` (`DATE`), `status` (`planning` | `under_construction` | `completed`), `description` (`TEXT`).

### `building_floors`
Physical floor levels within a project (`stilt_basement`, `ground_shops`, `residential_floor`, `terrace`).
- **PK:** `id` (`INTEGER`)
- **FK:** `project_id -> projects.id` (`ON DELETE CASCADE`, IX)
- **Composite Unique:** `uq_building_floors_project_name (project_id, name)`
- **Columns:** `name` (`VARCHAR(80)`), `floor_type` (`VARCHAR(32)`), `floor_number` (`INTEGER`), `sort_order` (`INTEGER`), `total_units_planned` (`INTEGER`, default `0`), `notes` (`VARCHAR(255)`).

---

## 3. Construction Stages, Milestones & Site Logs

### `construction_stages`
Standardized 15+ construction stages (`project` or `floor` scope).
- **PK:** `id` (`INTEGER`)
- **Unique / Indexes:** `name` (`VARCHAR(120)`, UQ), `scope` (`VARCHAR(20)`, IX), `sequence_order` (`INTEGER`, IX)
- **Columns:** `is_default` (`BOOLEAN`), `is_active` (`BOOLEAN`).

### `project_milestones`
Project-level and repeating floor-level construction milestones.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `floor_id -> building_floors.id` (`CASCADE`, IX, nullable), `stage_id -> construction_stages.id` (`RESTRICT`, IX), `verified_by_user_id -> users.id` (`SET NULL`, nullable)
- **Columns:** `stage_name` (`VARCHAR(120)`), `scope` (`VARCHAR(20)`), `sequence_order` (`INTEGER`), `completion_percentage` (`INTEGER`, `0–100`), `status` (`not_started` | `in_progress` | `completed`, IX), `completed_at` (`TIMESTAMPTZ`), `is_verified` (`BOOLEAN`), `verified_at` (`TIMESTAMPTZ`).

### `site_progress_logs`
Immutable daily progress and trade labor headcount logs.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `milestone_id -> project_milestones.id` (`CASCADE`, IX), `logged_by_user_id -> users.id` (`RESTRICT`, IX)
- **Columns:** `log_date` (`DATE`, IX), `completion_percentage` (`INTEGER`), `masons_count` (`INTEGER`), `helpers_count` (`INTEGER`), `electricians_count` (`INTEGER`), `plumbers_count` (`INTEGER`), `notes` (`TEXT`).

### `site_photos`
Timestamped site photos stored via `StorageService`.
- **PK:** `id` (`INTEGER`)
- **FKs:** `progress_log_id -> site_progress_logs.id` (`CASCADE`, IX), `project_id -> projects.id` (`CASCADE`, IX), `milestone_id -> project_milestones.id` (`CASCADE`, IX), `uploaded_by_user_id -> users.id` (`RESTRICT`)
- **Unique:** `storage_key` (`VARCHAR(255)`, UQ)
- **Columns:** `original_filename` (`VARCHAR(255)`), `content_type` (`VARCHAR(100)`), `caption` (`VARCHAR(255)`), `captured_at` (`TIMESTAMPTZ`).

---

## 4. Material Inventory, BOQ & Anti-Pilferage Stock Ledger

### `materials`
Standardized construction material catalog.
- **PK:** `id` (`INTEGER`)
- **Unique / Indexes:** `code` (`VARCHAR(32)`, UQ, IX), `name` (`VARCHAR(120)`, UQ), `category` (`VARCHAR(60)`, IX)
- **Columns:** `unit` (`VARCHAR(24)`), `default_reorder_level` (`FLOAT`), `reference_unit_price` (`FLOAT`, nullable — lumpsum estimate per unit, redacted for `site_engineer`), `is_active` (`BOOLEAN`).

### `boq_budgets`
Project-level Estimated vs. Actual material budgets.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `material_id -> materials.id` (`RESTRICT`, IX)
- **Composite Unique:** `uq_boq_project_material (project_id, material_id)`
- **Columns:** `estimated_quantity` (`FLOAT`), `estimated_unit_rate` (`FLOAT`), `low_stock_threshold` (`FLOAT`), `notes` (`VARCHAR(255)`).

### `purchase_orders`
Supplier material purchase orders (rates redacted for `site_engineer`).
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `material_id -> materials.id` (`RESTRICT`, IX), `vendor_id -> vendor_contractors.id` (`RESTRICT`, IX, nullable), `created_by_user_id -> users.id` (`RESTRICT`)
- **Unique / Indexes:** `po_number` (`VARCHAR(40)`, UQ, IX), `status` (`ordered` | `partially_received` | `received` | `cancelled`, IX)
- **Columns:** `vendor_name` (`VARCHAR(150)`), `ordered_quantity` (`FLOAT`), `unit_rate` (`FLOAT`), `expected_delivery_date` (`DATE`), `notes` (`TEXT`).

### `goods_receipt_notes`
Site gate receipts with mandatory challan/weighbridge slip photo.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `purchase_order_id -> purchase_orders.id` (`SET NULL`, IX, nullable), `material_id -> materials.id` (`RESTRICT`, IX), `received_by_user_id -> users.id` (`RESTRICT`), `verified_by_user_id -> users.id` (`SET NULL`, nullable)
- **Unique / Indexes:** `grn_number` (`VARCHAR(40)`, UQ, IX), `verification_status` (`pending_verification` | `verified` | `flagged`, IX)
- **Columns:** `received_quantity` (`FLOAT`), `challan_number` (`VARCHAR(80)`), `vehicle_number` (`VARCHAR(40)`), `challan_photo_storage_key` (`VARCHAR(255)`), `challan_photo_filename` (`VARCHAR(255)`), `challan_photo_content_type` (`VARCHAR(100)`), `received_at` (`TIMESTAMPTZ`), `verified_at` (`TIMESTAMPTZ`), `notes` (`TEXT`).

### `material_consumptions`
Daily on-site material usage entries (live stock = `Total GRN - Total Consumed`).
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `floor_id -> building_floors.id` (`SET NULL`, IX, nullable), `material_id -> materials.id` (`RESTRICT`, IX), `logged_by_user_id -> users.id` (`RESTRICT`)
- **Columns:** `consumption_date` (`DATE`, IX), `quantity_consumed` (`FLOAT`), `purpose_notes` (`TEXT`).

---

## 5. Contractors & Material Vendors (Procurement-to-Pay)

### `vendor_contractors`
Unified party directory cleanly segregated by `vendor_type` (`material_supplier` for `/vendors` vs. execution trades for `/contractors`).
- **PK:** `id` (`INTEGER`)
- **Unique / Indexes:** `name` (`VARCHAR(150)`, UQ, IX), `vendor_type` (`VARCHAR(40)`, IX), `phone` (`VARCHAR(20)`, IX)
- **Columns:** `contact_person`, `email`, `pan_number`, `gst_number`, `bank_account_name`, `bank_account_number`, `bank_ifsc`, `bank_name`, `agreed_rate_summary`, `credit_terms_days` (`INTEGER`, default `30`), `supplied_categories`, `city` (default `"Ghaziabad"`), `opening_balance` (`FLOAT`, default `0.0`), `opening_balance_date` (`DATE`, nullable), `opening_balance_notes` (`VARCHAR(255)`, nullable), `is_active` (`BOOLEAN`).

### `contractor_work_orders`
Execution scope, contract value, and retention % per project contractor.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `vendor_id -> vendor_contractors.id` (`RESTRICT`, IX)
- **Unique / Indexes:** `work_order_number` (`VARCHAR(40)`, UQ, IX), `status` (`active` | `completed` | `cancelled`, IX)
- **Columns:** `scope_description` (`VARCHAR(300)`), `contract_amount` (`FLOAT`), `retention_percentage` (`FLOAT`, default `5.0`), `notes` (`TEXT`).

### `contractor_bills`
Milestone-gated contractor tranche, advance, final, and retention release bills.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `work_order_id -> contractor_work_orders.id` (`CASCADE`, IX), `vendor_id -> vendor_contractors.id` (`RESTRICT`, IX), `linked_milestone_id -> project_milestones.id` (`SET NULL`, IX, nullable), `approved_by_user_id -> users.id` (`SET NULL`, nullable)
- **Unique / Indexes:** `bill_number` (`VARCHAR(40)`, UQ, IX), `status` (`pending_approval` | `approved` | `partially_paid` | `paid` | `rejected`, IX)
- **Columns:** `bill_type` (`milestone_tranche` | `advance` | `final_settlement` | `retention_release`), `bill_date` (`DATE`), `gross_amount`, `retention_held`, `advance_adjusted`, `net_payable` (`FLOAT`), `approved_at` (`TIMESTAMPTZ`), `notes` (`TEXT`).

### `contractor_payments`
Split-mode contractor payouts (`neft_rtgs`, `cheque`, `upi`, `cash`, or dynamic `payment_mode`).
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `vendor_id -> vendor_contractors.id` (`RESTRICT`, IX), `bill_id -> contractor_bills.id` (`CASCADE`, IX), `recorded_by_user_id -> users.id` (`RESTRICT`)
- **Unique / Indexes:** `payment_number` (`VARCHAR(40)`, UQ, IX), `payment_date` (`DATE`, IX)
- **Columns:** `amount_paid` (`FLOAT`), `payment_mode` (`VARCHAR(32)`), `reference_number` (`VARCHAR(100)`), `notes` (`TEXT`).

### `vendor_bills`
3-way matched supplier tax invoices (`PO + Verified GRN`) and PO advance requests.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `vendor_id -> vendor_contractors.id` (`RESTRICT`, IX), `purchase_order_id -> purchase_orders.id` (`RESTRICT`, IX), `approved_by_user_id -> users.id` (`SET NULL`, nullable), `created_by_user_id -> users.id` (`RESTRICT`)
- **Unique / Indexes:** `bill_number` (`VARCHAR(40)`, UQ, IX), `due_date` (`DATE`, IX), `status` (`pending_approval` | `approved` | `partially_paid` | `paid` | `rejected`, IX)
- **Columns:** `bill_type` (`invoice` | `advance`), `vendor_invoice_number` (`VARCHAR(80)`), `bill_date` (`DATE`), `invoiced_quantity`, `base_amount`, `gst_amount`, `tds_deducted`, `debit_note_amount`, `advance_adjusted`, `net_payable` (`FLOAT`), `approved_at` (`TIMESTAMPTZ`), `notes` (`TEXT`).

### `vendor_bill_grns`
Join table allocating verified GRN quantities to a `vendor_bill`.
- **PK:** `id` (`INTEGER`)
- **FKs:** `vendor_bill_id -> vendor_bills.id` (`CASCADE`, IX), `grn_id -> goods_receipt_notes.id` (`RESTRICT`, IX)
- **Composite Unique:** `uq_vendor_bill_grn_pair (vendor_bill_id, grn_id)`
- **Columns:** `billed_quantity` (`FLOAT`).

### `vendor_payments`
Split-mode supplier payouts recorded against approved `vendor_bills`.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `vendor_id -> vendor_contractors.id` (`RESTRICT`, IX), `bill_id -> vendor_bills.id` (`CASCADE`, IX), `recorded_by_user_id -> users.id` (`RESTRICT`)
- **Unique:** `payment_number` (`VARCHAR(40)`, UQ, IX)
- **Columns:** `payment_date` (`DATE`), `amount_paid` (`FLOAT`), `payment_mode` (`VARCHAR(24)`), `reference_number` (`VARCHAR(80)`), `notes` (`TEXT`).

---

## 6. Unit Inventory, Sales, Collections & Legal Documents

### `units`
Sellable 1–5 BHK flats and ground-floor commercial shops with transactional hold/booking locks.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `floor_id -> building_floors.id` (`CASCADE`, IX), `hold_placed_by_user_id -> users.id` (`SET NULL`, nullable)
- **Composite Unique:** `uq_units_project_unit_number (project_id, unit_number)`
- **Indexes:** `unit_type`, `status` (`available` | `on_hold` | `booked` | `sold`), `hold_expires_at`
- **Columns:** `unit_number`, `unit_type`, `carpet_area_sqft`, `super_built_up_area_sqft`, `facing`, `rate_per_sqft`, `plc_amount`, `parking_charges`, `hold_prospect_name`, `hold_prospect_phone`, `hold_notes`, `hold_started_at`, `hold_expires_at`, `booked_at`, `sold_at`, `buyer_name_ref`, `notes`.

### `unit_cost_sheets`
Versioned itemized buyer price quotations with GST and maintenance deposit.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `unit_id -> units.id` (`CASCADE`, IX), `created_by_user_id -> users.id` (`RESTRICT`)
- **Unique:** `quote_number` (`VARCHAR(40)`, UQ, IX)
- **Columns:** `prospect_name`, `prospect_phone`, `unit_area_sqft`, `base_rate_per_sqft`, `negotiated_rate_per_sqft`, `effective_rate_per_sqft`, `base_price`, `discount_amount`, `plc_amount`, `parking_charges`, `taxable_subtotal`, `gst_percentage`, `gst_amount`, `maintenance_deposit`, `total_payable`, `valid_until`, `notes`.

### `payment_plan_templates` & `payment_plan_milestones`
Reusable Construction-Linked (`clp`) and `time_linked` installment templates (percentages sum to `100%`).
- `payment_plan_templates`: `id` (PK), `name` (UQ, IX), `plan_type` (IX), `description`, `is_default`, `is_active`, `created_by_user_id -> users.id` (`SET NULL`).
- `payment_plan_milestones`: `id` (PK), `template_id -> payment_plan_templates.id` (`CASCADE`, IX), `sequence_order`, `label`, `percentage`, `construction_stage_name`, `days_from_booking`, `notes`.

### `unit_payment_schedules`
Concrete installment rows generated for a unit from a Cost Sheet + Payment Plan Template.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `unit_id -> units.id` (`CASCADE`, IX), `cost_sheet_id -> unit_cost_sheets.id` (`CASCADE`, IX), `template_id -> payment_plan_templates.id` (`RESTRICT`, IX), `linked_milestone_id -> project_milestones.id` (`SET NULL`, IX, nullable)
- **Columns:** `sequence_order`, `label`, `plan_type`, `percentage`, `amount_due`, `construction_stage_name`, `days_from_booking`, `target_due_date`, `status` (`pending` | `due` | `demanded` | `paid`, IX), `notes`.

### `buyers`
Buyer and co-applicant KYC profile (`1:1` per booked/sold unit).
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `unit_id -> units.id` (`CASCADE`, UQ, IX)
- **Columns:** `full_name`, `phone` (IX), `email`, `pan_number`, `aadhaar_last4`, `address`, `co_applicant_name`, `co_applicant_phone`, `co_applicant_pan`, `notes`.

### `demand_letters`
Milestone-triggered or schedule-due payment demand notices (`1:1` per `unit_payment_schedules` row to prevent duplicates).
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `unit_id -> units.id` (`CASCADE`, IX), `buyer_id -> buyers.id` (`SET NULL`, IX), `schedule_item_id -> unit_payment_schedules.id` (`CASCADE`, UQ, IX), `linked_milestone_id -> project_milestones.id` (`SET NULL`, IX), `issued_by_user_id -> users.id` (`SET NULL`)
- **Unique / Indexes:** `demand_number` (`VARCHAR(40)`, UQ, IX), `due_date` (IX), `status` (`issued` | `partially_paid` | `paid` | `cancelled`, IX)
- **Columns:** `milestone_label`, `demand_date`, `demand_amount`, `notes`.

### `buyer_payments`
Split-mode buyer receipts with sequential receipt numbers.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `unit_id -> units.id` (`CASCADE`, IX), `buyer_id -> buyers.id` (`SET NULL`, IX), `demand_letter_id -> demand_letters.id` (`SET NULL`, IX), `recorded_by_user_id -> users.id` (`RESTRICT`)
- **Unique / Indexes:** `receipt_number` (`VARCHAR(40)`, UQ, IX), `payment_date` (`DATE`, IX)
- **Columns:** `amount_received`, `payment_mode`, `reference_number`, `bank_name`, `notes`.

### `generated_documents`
Versioned audit register for `.docx` & `.pdf` legal documents (`bayana_patra`, `allotment_letter`, `bba`, `bank_noc`, `possession_letter`).
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`CASCADE`, IX), `unit_id -> units.id` (`CASCADE`, IX), `buyer_id -> buyers.id` (`RESTRICT`, IX), `cost_sheet_id -> unit_cost_sheets.id` (`SET NULL`), `generated_by_user_id -> users.id` (`RESTRICT`)
- **Unique / Composite Unique:** `document_number` (UQ, IX), `uq_generated_doc_unit_type_version (unit_id, document_type, version)`
- **Columns:** `document_type` (IX), `version`, `docx_storage_key`, `pdf_storage_key`, `bank_name`, `bank_branch`, `loan_reference`, `issue_date`, `possession_date`, `override_balance_warning`, `outstanding_balance_snapshot`, `notes`.

---

## 7. Central Notifications (3-Mode WhatsApp & SMS)

### `notification_rules`
Owner-configurable per-event channel rules and templates.
- **PK:** `id` (`INTEGER`)
- **Unique / Indexes:** `event_key` (`VARCHAR(64)`, UQ, IX), `category` (`VARCHAR(32)`, IX)
- **Columns:** `title`, `category`, `audience` (`internal_team` | `buyer` | `vendor` | `contractor` | `mixed`), `description`, `default_mode` (`spr_whatsapp_with_sms_fallback` | `user_whatsapp` | `sms`), `is_enabled`, `is_financial`, `default_recipient_roles` (`JSON`), `whatsapp_template_name`, `sms_dlt_template_id`, `message_template` (`TEXT`), `sort_order`.

### `notification_logs`
Central audit trail for every WhatsApp/SMS dispatch and resend.
- **PK:** `id` (`INTEGER`)
- **FKs:** `project_id -> projects.id` (`SET NULL`, IX), `triggered_by_user_id -> users.id` (`SET NULL`)
- **Indexes:** `event_key`, `category`, `channel_mode`, `recipient_phone`, `status` (`sent` | `fallback_sms_sent` | `opened_in_user_whatsapp` | `failed` | `skipped`), `is_financial`
- **Columns:** `recipient_name`, `recipient_phone`, `recipient_role`, `message_text`, `whatsapp_url`, `provider_name`, `provider_message_id`, `fallback_used`, `fallback_reason`, `error_message`, `reference_type`, `reference_id`, `resent_from_log_id`.

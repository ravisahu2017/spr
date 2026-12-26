export type UserRole =
  | "owner"
  | "project_owner"
  | "site_engineer"
  | "accounts_sales";

export type ThemeName = "spr-website" | "spr-employees";

export type ProjectStatus = "planning" | "under_construction" | "completed";

export type FloorType =
  | "stilt_basement"
  | "ground_shops"
  | "residential_floor"
  | "terrace";

export interface BuildingFloor {
  id: number;
  project_id: number;
  name: string;
  floor_type: FloorType;
  floor_number: number;
  sort_order: number;
  total_units_planned: number;
  notes: string | null;
  created_at: string;
}

export interface ProjectSummary {
  id: number;
  name: string;
  code: string;
  plot_address: string;
  total_plot_area_sqft: number;
  total_floors: number;
  start_date: string | null;
  target_completion_date: string | null;
  status: ProjectStatus;
  description: string | null;
  floor_count: number;
  created_at: string;
}

export interface ProjectDetail extends ProjectSummary {
  floors: BuildingFloor[];
}

export interface CreateProjectPayload {
  name: string;
  code: string;
  plot_address: string;
  total_plot_area_sqft: number;
  total_floors: number;
  start_date?: string | null;
  target_completion_date?: string | null;
  status: ProjectStatus;
  description?: string | null;
  auto_generate_floors: boolean;
  include_stilt_basement: boolean;
  include_ground_shops: boolean;
  default_units_per_floor: number;
}

export interface UpdateProjectPayload {
  name?: string;
  plot_address?: string;
  total_plot_area_sqft?: number;
  total_floors?: number;
  start_date?: string | null;
  target_completion_date?: string | null;
  status?: ProjectStatus;
  description?: string | null;
}

export interface CreateBuildingFloorPayload {
  name: string;
  floor_type: FloorType;
  floor_number: number;
  sort_order: number;
  total_units_planned: number;
  notes?: string | null;
}

export type StageScope = "project" | "floor";

export type MilestoneStatus = "not_started" | "in_progress" | "completed";

export interface ProjectMilestone {
  id: number;
  project_id: number;
  floor_id: number | null;
  floor_name: string | null;
  floor_number: number | null;
  stage_id: number;
  stage_name: string;
  scope: StageScope;
  sequence_order: number;
  completion_percentage: number;
  status: MilestoneStatus;
  completed_at: string | null;
  is_verified: boolean;
  verified_by_user_id: number | null;
  verified_at: string | null;
}

export interface SitePhoto {
  id: number;
  progress_log_id: number;
  project_id: number;
  milestone_id: number;
  original_filename: string;
  content_type: string;
  caption: string | null;
  captured_at: string;
  image_url: string;
}

export interface SiteProgressLog {
  id: number;
  project_id: number;
  milestone_id: number;
  stage_name: string;
  floor_name: string | null;
  logged_by_user_id: number;
  logged_by_name: string;
  log_date: string;
  completion_percentage: number;
  masons_count: number;
  helpers_count: number;
  electricians_count: number;
  plumbers_count: number;
  notes: string | null;
  photos: SitePhoto[];
  created_at: string;
}

export interface ProjectConstructionBoard {
  project_id: number;
  project_name: string;
  project_code: string;
  overall_completion_percentage: number;
  total_milestones: number;
  completed_milestones: number;
  in_progress_milestones: number;
  milestones: ProjectMilestone[];
  recent_logs: SiteProgressLog[];
}

export interface SiteProgressLogCreatePayload {
  milestone_id: number;
  log_date: string;
  completion_percentage: number;
  masons_count: number;
  helpers_count: number;
  electricians_count: number;
  plumbers_count: number;
  notes?: string | null;
}

export type POStatus =
  | "ordered"
  | "partially_received"
  | "received"
  | "cancelled";

export type GRNVerificationStatus =
  | "pending_verification"
  | "verified"
  | "flagged";

export interface MaterialItem {
  id: number;
  code: string;
  name: string;
  category: string;
  unit: string;
  default_reorder_level: number;
  reference_unit_price: number | null;
  is_active: boolean;
}

export interface LiveStockItem {
  material_id: number;
  material_code: string;
  material_name: string;
  category: string;
  unit: string;
  boq_estimated_qty: number;
  estimated_budget_amount: number | null;
  total_ordered_qty: number;
  total_grn_qty: number;
  total_consumed_qty: number;
  live_stock_qty: number;
  low_stock_threshold: number;
  is_low_stock: boolean;
  is_boq_overrun: boolean;
  boq_variance_qty: number;
}

export interface PurchaseOrderLineItem {
  id: number;
  material_id: number;
  material_name: string;
  material_unit: string;
  ordered_quantity: number;
  received_quantity: number;
  unit_rate: number | null;
  line_total: number | null;
}

export interface PurchaseOrderItem {
  id: number;
  po_number: string;
  project_id: number;
  material_id: number;
  material_name: string;
  material_unit: string;
  vendor_id: number | null;
  vendor_name: string;
  ordered_quantity: number;
  unit_rate: number | null;
  total_amount: number | null;
  items: PurchaseOrderLineItem[];
  expected_delivery_date: string | null;
  status: POStatus;
  created_by_name: string;
  notes: string | null;
  created_at: string;
}

export interface GoodsReceiptNoteItem {
  id: number;
  grn_number: string;
  project_id: number;
  purchase_order_id: number | null;
  po_number: string | null;
  material_id: number;
  material_name: string;
  material_unit: string;
  received_quantity: number;
  challan_number: string;
  vehicle_number: string | null;
  challan_photo_url: string;
  received_by_name: string;
  received_at: string;
  verification_status: GRNVerificationStatus;
  verified_at: string | null;
  notes: string | null;
}

export interface GRNApproveAndRaiseBillPayload {
  vendor_invoice_number: string;
  bill_date: string;
  due_date?: string | null;
  base_amount: number;
  gst_amount?: number;
  tds_deducted?: number;
  debit_note_amount?: number;
  advance_adjusted?: number;
  approve_bill_immediately?: boolean;
  notes?: string | null;
}

export interface GRNApproveAndRaiseBillResult {
  grn: GoodsReceiptNoteItem;
  bill_id: number;
  bill_number: string;
  bill_status: string;
  net_payable: number;
}

export interface MaterialConsumptionItem {
  id: number;
  project_id: number;
  floor_id: number | null;
  floor_name: string | null;
  material_id: number;
  material_name: string;
  material_unit: string;
  consumption_date: string;
  quantity_consumed: number;
  logged_by_name: string;
  purpose_notes: string | null;
  created_at: string;
}

export interface ProjectInventoryBoard {
  project_id: number;
  project_name: string;
  project_code: string;
  total_materials_tracked: number;
  low_stock_alerts_count: number;
  boq_overrun_alerts_count: number;
  pending_grns_count: number;
  stock_items: LiveStockItem[];
  purchase_orders: PurchaseOrderItem[];
  grns: GoodsReceiptNoteItem[];
  recent_consumptions: MaterialConsumptionItem[];
}

export type VendorType = string;

export type ContractorTradeType = string;

export type WorkOrderStatus = "active" | "completed" | "cancelled";

export type ContractorBillType =
  | "milestone_tranche"
  | "advance"
  | "final_settlement"
  | "retention_release";

export type ContractorBillStatus =
  | "pending_approval"
  | "approved"
  | "partially_paid"
  | "paid"
  | "rejected";

export type ContractorPaymentMode = string;

export interface VendorContractor {
  id: number;
  name: string;
  vendor_type: VendorType;
  contact_person: string | null;
  phone: string;
  email: string | null;
  pan_number: string | null;
  gst_number: string | null;
  bank_account_name: string | null;
  bank_account_number: string | null;
  bank_ifsc: string | null;
  bank_name: string | null;
  agreed_rate_summary: string | null;
  credit_terms_days: number;
  supplied_categories: string | null;
  city: string;
  opening_balance: number;
  opening_balance_date: string | null;
  opening_balance_notes: string | null;
  is_active: boolean;
}

export interface ContractorWorkOrder {
  id: number;
  work_order_number: string;
  project_id: number;
  vendor_id: number;
  vendor_name: string;
  vendor_type: VendorType;
  scope_description: string;
  contract_amount: number;
  retention_percentage: number;
  status: WorkOrderStatus;
  notes: string | null;
  created_at: string;
}

export interface ContractorBill {
  id: number;
  bill_number: string;
  project_id: number;
  work_order_id: number;
  work_order_number: string;
  vendor_id: number;
  vendor_name: string;
  linked_milestone_id: number | null;
  milestone_label: string | null;
  milestone_completion_percentage: number | null;
  milestone_is_verified: boolean | null;
  milestone_gate_passed: boolean;
  bill_type: ContractorBillType;
  bill_date: string;
  gross_amount: number;
  retention_held: number;
  advance_adjusted: number;
  net_payable: number;
  amount_paid: number;
  balance_remaining: number;
  status: ContractorBillStatus;
  approved_at: string | null;
  notes: string | null;
}

export interface ContractorPayment {
  id: number;
  payment_number: string;
  project_id: number;
  vendor_id: number;
  vendor_name: string;
  bill_id: number;
  bill_number: string;
  payment_date: string;
  amount_paid: number;
  payment_mode: ContractorPaymentMode;
  reference_number: string | null;
  recorded_by_name: string;
  notes: string | null;
}

export interface VendorLedgerSummary {
  vendor_id: number;
  vendor_name: string;
  vendor_type: VendorType;
  opening_balance: number;
  opening_balance_date: string | null;
  total_contract_value: number;
  total_gross_billed: number;
  advances_paid: number;
  retention_held_balance: number;
  total_paid: number;
  net_balance_payable: number;
  pending_approval_amount: number;
}

export interface ProjectContractorBoard {
  project_id: number;
  project_name: string;
  project_code: string;
  active_work_orders_count: number;
  total_paid_amount: number;
  total_retention_held: number;
  total_net_payable: number;
  pending_bills_count: number;
  vendor_ledger: VendorLedgerSummary[];
  work_orders: ContractorWorkOrder[];
  bills: ContractorBill[];
  payments: ContractorPayment[];
}

export type VendorBillType = "invoice" | "advance";

export type VendorBillStatus =
  | "pending_approval"
  | "approved"
  | "partially_paid"
  | "paid"
  | "rejected";

export interface VendorBillGrnAllocation {
  grn_id: number;
  grn_number: string;
  challan_number: string;
  received_quantity: number;
  billed_quantity: number;
  verification_status: GRNVerificationStatus;
}

export interface VendorBill {
  id: number;
  bill_number: string;
  project_id: number;
  vendor_id: number;
  vendor_name: string;
  purchase_order_id: number;
  po_number: string;
  material_name: string;
  material_unit: string;
  bill_type: VendorBillType;
  vendor_invoice_number: string;
  bill_date: string;
  due_date: string;
  is_overdue: boolean;
  invoiced_quantity: number;
  base_amount: number;
  gst_amount: number;
  tds_deducted: number;
  debit_note_amount: number;
  advance_adjusted: number;
  net_payable: number;
  amount_paid: number;
  balance_remaining: number;
  status: VendorBillStatus;
  approved_at: string | null;
  grn_links: VendorBillGrnAllocation[];
  notes: string | null;
}

export interface VendorPayment {
  id: number;
  payment_number: string;
  project_id: number;
  vendor_id: number;
  vendor_name: string;
  bill_id: number;
  bill_number: string;
  vendor_invoice_number: string;
  payment_date: string;
  amount_paid: number;
  payment_mode: ContractorPaymentMode;
  reference_number: string | null;
  recorded_by_name: string;
  notes: string | null;
}

export interface EligibleGrnForBilling {
  grn_id: number;
  grn_number: string;
  purchase_order_id: number;
  po_number: string;
  vendor_id: number | null;
  vendor_name: string;
  material_name: string;
  material_unit: string;
  challan_number: string;
  received_at: string;
  verification_status: GRNVerificationStatus;
  received_quantity: number;
  already_billed_quantity: number;
  remaining_billable_quantity: number;
  po_unit_rate: number;
}

export interface VendorPayableLedgerRow {
  vendor_id: number;
  vendor_name: string;
  credit_terms_days: number;
  supplied_categories: string | null;
  opening_balance: number;
  opening_balance_date: string | null;
  total_po_value: number;
  verified_grn_value: number;
  total_invoiced: number;
  advances_paid: number;
  total_paid: number;
  outstanding_payable: number;
  pending_approval_amount: number;
  overdue_amount: number;
  overdue_bills_count: number;
}

export interface ProjectVendorBoard {
  project_id: number;
  project_name: string;
  project_code: string;
  active_pos_count: number;
  total_po_value: number;
  total_verified_grn_value: number;
  total_invoiced_amount: number;
  total_paid_amount: number;
  total_outstanding_payable: number;
  pending_bills_count: number;
  overdue_bills_count: number;
  vendor_ledger: VendorPayableLedgerRow[];
  purchase_orders: PurchaseOrderItem[];
  eligible_grns: EligibleGrnForBilling[];
  bills: VendorBill[];
  payments: VendorPayment[];
}

export interface ProjectProgressSummary {
  project_id: number;
  project_name: string;
  project_code: string;
  status: ProjectStatus;
  plot_address: string;
  floor_count: number;
  overall_completion_percentage: number;
  completed_milestones: number;
  in_progress_milestones: number;
  total_milestones: number;
  boq_estimated_budget: number;
  contractor_contract_value: number;
  total_estimated_budget: number;
  material_procurement_spend: number;
  contractor_paid_amount: number;
  vendor_paid_amount?: number;
  total_expenditure_to_date: number;
  low_stock_alerts_count: number;
  boq_overrun_alerts_count: number;
  pending_bills_count: number;
  pending_bills_amount: number;
}

export interface KeyStockAlertSummary {
  project_id: number;
  project_code: string;
  project_name: string;
  material_id: number;
  material_code: string;
  material_name: string;
  category: string;
  unit: string;
  live_stock_qty: number;
  low_stock_threshold: number;
  is_low_stock: boolean;
  is_boq_overrun: boolean;
}

export interface PendingBillSummary {
  bill_id: number;
  bill_number: string;
  bill_category?: "contractor" | "vendor";
  project_id: number;
  project_code: string;
  vendor_name: string;
  bill_type: ContractorBillType | VendorBillType;
  bill_date: string;
  net_payable: number;
  balance_remaining: number;
  status: ContractorBillStatus | VendorBillStatus;
  milestone_label: string | null;
  milestone_gate_passed: boolean;
}

export interface DashboardSitePhotoItem {
  photo_id: number;
  project_id: number;
  project_code: string;
  project_name: string;
  stage_name: string;
  floor_name: string | null;
  caption: string | null;
  captured_at: string;
  image_url: string;
  uploaded_by_name: string;
}

export interface OwnerDashboardData {
  total_projects: number;
  active_projects_count: number;
  average_completion_percentage: number;
  total_estimated_budget: number;
  total_expenditure_to_date: number;
  total_material_spend: number;
  total_contractor_paid: number;
  total_vendor_paid?: number;
  total_low_stock_alerts: number;
  total_boq_overruns: number;
  total_pending_bills_count: number;
  total_pending_bills_amount: number;
  total_pending_grns_count: number;
  projects: ProjectProgressSummary[];
  key_stock_summary: KeyStockAlertSummary[];
  pending_bills: PendingBillSummary[];
  recent_photos: DashboardSitePhotoItem[];
}

export interface HealthStatus {
  status: "ok" | "degraded" | string;
  environment: string;
  database: string;
  storage_backend: string;
  storage_ready: boolean;
}

export interface RoleCapabilities {
  can_view_sales_pricing: boolean;
  can_view_profit_margins: boolean;
  can_manage_users: boolean;
  can_log_site_progress: boolean;
  can_modify_verified_site_logs: boolean;
  can_delete_audit_trails: boolean;
  can_manage_pos: boolean;
  can_verify_grn: boolean;
  can_manage_unit_inventory: boolean;
  can_manage_collections: boolean;
}

export interface StaffUser {
  id: number;
  full_name: string;
  phone: string;
  email: string | null;
  role: UserRole;
  assigned_project_ids: number[];
  is_active: boolean;
  capabilities: RoleCapabilities;
  created_at: string;
}

export interface LoginPayload {
  phone: string;
  password: string;
}

export interface AuthSession {
  session_token: string;
  expires_at: string;
  user: StaffUser;
}

export interface CreateUserPayload {
  full_name: string;
  phone: string;
  email?: string | null;
  role: UserRole;
  password: string;
  assigned_project_ids?: number[];
  is_active?: boolean;
}

export interface UpdateUserPayload {
  full_name?: string;
  email?: string | null;
  role?: UserRole;
  password?: string;
  assigned_project_ids?: number[];
  is_active?: boolean;
}

export interface ValidationErrorDetail {
  loc?: Array<string | number>;
  msg?: string;
}

export interface ApiErrorPayload {
  detail?: string | ValidationErrorDetail[];
  message?: string;
}

export type UnitType = string;

export type UnitStatus = "available" | "on_hold" | "booked" | "sold";

export interface UnitItem {
  id: number;
  project_id: number;
  floor_id: number;
  floor_name: string;
  floor_type: FloorType;
  floor_number: number;
  floor_sort_order: number;
  unit_number: string;
  unit_type: UnitType;
  carpet_area_sqft: number;
  super_built_up_area_sqft: number;
  facing: string | null;
  rate_per_sqft: number;
  plc_amount: number;
  parking_charges: number;
  base_price: number;
  indicative_total: number;
  status: UnitStatus;
  hold_prospect_name: string | null;
  hold_prospect_phone: string | null;
  hold_notes: string | null;
  hold_placed_by_name: string | null;
  hold_started_at: string | null;
  hold_expires_at: string | null;
  hold_remaining_seconds: number | null;
  booked_at: string | null;
  sold_at: string | null;
  buyer_name_ref: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface FloorUnitGroup {
  floor_id: number;
  floor_name: string;
  floor_type: FloorType;
  floor_number: number;
  sort_order: number;
  units: UnitItem[];
}

export interface UnitInventorySummary {
  total_units: number;
  available_count: number;
  on_hold_count: number;
  booked_count: number;
  sold_count: number;
  total_available_value: number;
  total_booked_sold_value: number;
}

export interface ProjectUnitMatrix {
  project_id: number;
  project_name: string;
  project_code: string;
  summary: UnitInventorySummary;
  floors: FloorUnitGroup[];
  auto_released_holds_count: number;
}

export interface CreateUnitPayload {
  floor_id: number;
  unit_number: string;
  unit_type: UnitType;
  carpet_area_sqft: number;
  super_built_up_area_sqft: number;
  facing?: string | null;
  rate_per_sqft: number;
  plc_amount: number;
  parking_charges: number;
  notes?: string | null;
}

export interface BatchCreateUnitsPayload {
  floor_id: number;
  prefix: string;
  start_number: number;
  count: number;
  pad_width: number;
  unit_type: UnitType;
  carpet_area_sqft: number;
  super_built_up_area_sqft: number;
  facing?: string | null;
  rate_per_sqft: number;
  plc_amount: number;
  parking_charges: number;
  notes?: string | null;
}

export interface UpdateUnitPayload {
  unit_number?: string;
  unit_type?: UnitType;
  carpet_area_sqft?: number;
  super_built_up_area_sqft?: number;
  facing?: string | null;
  rate_per_sqft?: number;
  plc_amount?: number;
  parking_charges?: number;
  notes?: string | null;
}

export interface UnitHoldPayload {
  prospect_name: string;
  prospect_phone?: string | null;
  hold_hours: number;
  hold_notes?: string | null;
}

export interface UnitTransitionPayload {
  target_status: UnitStatus;
  buyer_name_ref?: string | null;
  prospect_name?: string | null;
  prospect_phone?: string | null;
  hold_hours?: number;
  notes?: string | null;
}

export type FaqModule =
  | "projects"
  | "construction"
  | "inventory"
  | "contractors"
  | "vendors"
  | "unit_sales"
  | "collections"
  | "documents"
  | "staff"
  | "account";

export interface FaqItem {
  id: number;
  question: string;
  answer_summary: string;
  steps: string[];
  module: FaqModule;
  target_roles: UserRole[];
  action_label: string | null;
  action_route: string | null;
  keywords: string | null;
  sort_order: number;
  is_active: boolean;
  updated_at: string;
}

export interface CreateFaqPayload {
  question: string;
  answer_summary: string;
  steps: string[];
  module: FaqModule;
  target_roles: UserRole[];
  action_label?: string | null;
  action_route?: string | null;
  keywords?: string | null;
  sort_order?: number;
}

export interface UpdateFaqPayload {
  question?: string;
  answer_summary?: string;
  steps?: string[];
  module?: FaqModule;
  target_roles?: UserRole[];
  action_label?: string | null;
  action_route?: string | null;
  keywords?: string | null;
  sort_order?: number;
  is_active?: boolean;
}

export type PaymentPlanType = "clp" | "time_linked";

export type ScheduleItemStatus = "pending" | "due" | "demanded" | "paid";

export interface CostSheetItem {
  id: number;
  quote_number: string;
  project_id: number;
  project_name: string;
  project_code: string;
  unit_id: number;
  unit_number: string;
  unit_type: UnitType;
  floor_name: string;
  facing: string | null;
  carpet_area_sqft: number;
  prospect_name: string | null;
  prospect_phone: string | null;
  unit_area_sqft: number;
  base_rate_per_sqft: number;
  negotiated_rate_per_sqft: number | null;
  effective_rate_per_sqft: number;
  base_price: number;
  discount_amount: number;
  plc_amount: number;
  parking_charges: number;
  taxable_subtotal: number;
  gst_percentage: number;
  gst_amount: number;
  maintenance_deposit: number;
  total_payable: number;
  valid_until: string | null;
  notes: string | null;
  created_by_name: string;
  created_at: string;
}

export interface CostSheetCreatePayload {
  prospect_name?: string | null;
  prospect_phone?: string | null;
  negotiated_rate_per_sqft?: number | null;
  discount_amount: number;
  plc_amount?: number | null;
  parking_charges?: number | null;
  maintenance_deposit: number;
  gst_percentage: number;
  valid_until?: string | null;
  notes?: string | null;
}

export interface PaymentPlanMilestoneItem {
  id: number;
  sequence_order: number;
  label: string;
  percentage: number;
  construction_stage_name: string | null;
  days_from_booking: number | null;
  notes: string | null;
}

export interface PaymentPlanTemplateItem {
  id: number;
  name: string;
  plan_type: PaymentPlanType;
  description: string | null;
  is_default: boolean;
  is_active: boolean;
  milestones: PaymentPlanMilestoneItem[];
}

export interface PaymentPlanTemplateCreatePayload {
  name: string;
  plan_type: PaymentPlanType;
  description?: string | null;
  milestones: {
    label: string;
    percentage: number;
    construction_stage_name?: string | null;
    days_from_booking?: number | null;
    notes?: string | null;
  }[];
}

export interface UnitPaymentScheduleItem {
  id: number;
  project_id: number;
  unit_id: number;
  cost_sheet_id: number;
  template_id: number;
  template_name: string;
  sequence_order: number;
  label: string;
  plan_type: PaymentPlanType;
  percentage: number;
  amount_due: number;
  linked_milestone_id: number | null;
  linked_milestone_label: string | null;
  linked_milestone_completion_percentage: number | null;
  linked_milestone_is_verified: boolean | null;
  construction_stage_name: string | null;
  days_from_booking: number | null;
  target_due_date: string | null;
  status: ScheduleItemStatus;
  notes: string | null;
}

export interface UnitSalesDetail {
  unit_id: number;
  unit_number: string;
  unit_type: UnitType;
  unit_status: UnitStatus;
  project_id: number;
  floor_name: string;
  cost_sheets: CostSheetItem[];
  active_schedule: UnitPaymentScheduleItem[];
}

export type DemandLetterStatus =
  | "issued"
  | "partially_paid"
  | "paid"
  | "cancelled";

export interface BuyerKycItem {
  id: number;
  project_id: number;
  unit_id: number;
  unit_number: string;
  floor_name: string;
  full_name: string;
  phone: string;
  email: string | null;
  pan_number: string | null;
  aadhaar_last4: string | null;
  address: string | null;
  co_applicant_name: string | null;
  co_applicant_phone: string | null;
  co_applicant_pan: string | null;
  notes: string | null;
}

export interface BuyerKycUpsertPayload {
  unit_id: number;
  full_name: string;
  phone: string;
  email?: string | null;
  pan_number?: string | null;
  aadhaar_last4?: string | null;
  address?: string | null;
  co_applicant_name?: string | null;
  co_applicant_phone?: string | null;
  co_applicant_pan?: string | null;
  notes?: string | null;
}

export interface DemandLetterItem {
  id: number;
  demand_number: string;
  project_id: number;
  project_name: string;
  project_code: string;
  unit_id: number;
  unit_number: string;
  floor_name: string;
  buyer_id: number | null;
  buyer_name: string;
  buyer_phone: string | null;
  buyer_address: string | null;
  schedule_item_id: number;
  linked_milestone_id: number | null;
  milestone_label: string;
  demand_date: string;
  due_date: string;
  is_overdue: boolean;
  demand_amount: number;
  amount_paid: number;
  balance_remaining: number;
  status: DemandLetterStatus;
  notes: string | null;
}

export interface BuyerPaymentCreatePayload {
  unit_id: number;
  demand_letter_id?: number | null;
  payment_date: string;
  amount_received: number;
  payment_mode: ContractorPaymentMode;
  reference_number?: string | null;
  bank_name?: string | null;
  override_balance_cap?: boolean;
  notes?: string | null;
}

export interface BuyerPaymentItem {
  id: number;
  receipt_number: string;
  project_id: number;
  project_name: string;
  project_code: string;
  unit_id: number;
  unit_number: string;
  floor_name: string;
  buyer_id: number | null;
  buyer_name: string;
  buyer_phone: string | null;
  buyer_pan: string | null;
  buyer_address: string | null;
  demand_letter_id: number | null;
  demand_number: string | null;
  payment_date: string;
  amount_received: number;
  payment_mode: ContractorPaymentMode;
  reference_number: string | null;
  bank_name: string | null;
  recorded_by_name: string;
  notes: string | null;
}

export interface UnitCollectionLedgerRow {
  unit_id: number;
  unit_number: string;
  floor_name: string;
  unit_type: UnitType;
  unit_status: UnitStatus;
  buyer_id: number | null;
  buyer_name: string;
  buyer_phone: string | null;
  co_applicant_name: string | null;
  total_unit_cost: number;
  total_demanded: number;
  total_collected: number;
  balance_due: number;
  overdue_amount: number;
  has_overdue: boolean;
  next_due_label: string | null;
}

export interface DemandTriggerSummary {
  demands_created: number;
  created_demand_numbers: string[];
}

export interface ProjectCollectionBoard {
  project_id: number;
  project_name: string;
  project_code: string;
  booked_units_count: number;
  total_receivable: number;
  total_demanded: number;
  total_collected: number;
  pending_balance: number;
  overdue_amount: number;
  overdue_demands_count: number;
  unit_ledger: UnitCollectionLedgerRow[];
  demand_letters: DemandLetterItem[];
  payments: BuyerPaymentItem[];
  buyers: BuyerKycItem[];
}

export type LegalDocumentType =
  | "bayana_patra"
  | "allotment_letter"
  | "bba"
  | "bank_noc"
  | "possession_letter";

export interface LegalDocumentGeneratePayload {
  unit_id: number;
  document_type: LegalDocumentType;
  issue_date?: string | null;
  possession_date?: string | null;
  bank_name?: string | null;
  bank_branch?: string | null;
  loan_reference?: string | null;
  override_balance_warning?: boolean;
  notes?: string | null;
}

export interface GeneratedDocumentItem {
  id: number;
  document_number: string;
  project_id: number;
  project_name: string;
  project_code: string;
  unit_id: number;
  unit_number: string;
  floor_name: string;
  buyer_id: number;
  buyer_name: string;
  buyer_phone: string;
  document_type: LegalDocumentType;
  document_title: string;
  version: number;
  bank_name: string | null;
  bank_branch: string | null;
  loan_reference: string | null;
  issue_date: string;
  possession_date: string | null;
  override_balance_warning: boolean;
  outstanding_balance_snapshot: number;
  generated_by_name: string;
  generated_at: string;
  docx_download_url: string;
  pdf_download_url: string;
  notes: string | null;
}

export interface UnitDocumentReadinessItem {
  unit_id: number;
  unit_number: string;
  floor_name: string;
  unit_type: UnitType;
  unit_status: UnitStatus;
  has_buyer_kyc: boolean;
  buyer_name: string | null;
  has_cost_sheet: boolean;
  has_payment_schedule: boolean;
  total_unit_cost: number;
  total_collected: number;
  outstanding_balance: number;
}

export interface ProjectDocumentCenter {
  project_id: number;
  project_name: string;
  project_code: string;
  units: UnitDocumentReadinessItem[];
  documents: GeneratedDocumentItem[];
}

export type MasterCategory =
  | "contractor_trade"
  | "unit_type"
  | "unit_facing"
  | "payment_mode"
  | "hold_duration"
  | "gst_slab"
  | "material_category"
  | "material_unit";

export interface MasterOption {
  id: number;
  category: MasterCategory;
  code: string;
  label: string;
  description: string | null;
  sort_order: number;
  is_default: boolean;
  is_active: boolean;
  updated_at: string;
}

export interface MasterOptionCreatePayload {
  category: MasterCategory;
  code: string;
  label: string;
  description?: string | null;
  sort_order?: number;
}

export interface MasterOptionUpdatePayload {
  label?: string;
  description?: string | null;
  sort_order?: number;
  is_active?: boolean;
}

export interface MaterialCreatePayload {
  code: string;
  name: string;
  category: string;
  unit: string;
  default_reorder_level: number;
  reference_unit_price?: number | null;
}

export interface MaterialUpdatePayload {
  name?: string;
  category?: string;
  unit?: string;
  default_reorder_level?: number;
  reference_unit_price?: number | null;
  is_active?: boolean;
}

export interface BulkCsvRowError {
  row_number: number;
  identifier: string;
  reason: string;
}

export interface BulkCsvImportResult {
  created_count: number;
  updated_count: number;
  skipped_count: number;
  errors: BulkCsvRowError[];
}

export interface ConstructionStageItem {
  id: number;
  name: string;
  scope: StageScope;
  sequence_order: number;
  is_default: boolean;
  is_active: boolean;
}

export interface ConstructionStageCreatePayload {
  name: string;
  scope: StageScope;
  sequence_order: number;
}

export interface ConstructionStageUpdatePayload {
  name?: string;
  scope?: StageScope;
  sequence_order?: number;
  is_active?: boolean;
}

export type NotificationChannelMode =
  | "spr_whatsapp_with_sms_fallback"
  | "user_whatsapp"
  | "sms";

export type NotificationCategory =
  | "staff"
  | "construction"
  | "inventory"
  | "contractors"
  | "vendors"
  | "unit_sales"
  | "collections"
  | "documents";

export type NotificationAudience =
  | "internal_team"
  | "buyer"
  | "vendor"
  | "contractor"
  | "mixed";

export type NotificationDeliveryStatus =
  | "sent"
  | "fallback_sms_sent"
  | "opened_in_user_whatsapp"
  | "failed"
  | "skipped";

export interface NotificationRuleItem {
  id: number;
  event_key: string;
  title: string;
  category: NotificationCategory;
  audience: NotificationAudience;
  description: string;
  default_mode: NotificationChannelMode;
  is_enabled: boolean;
  is_financial: boolean;
  default_recipient_roles: UserRole[];
  whatsapp_template_name: string | null;
  sms_dlt_template_id: string | null;
  message_template: string;
  sort_order: number;
  updated_at: string;
}

export interface NotificationRuleUpdatePayload {
  default_mode?: NotificationChannelMode;
  is_enabled?: boolean;
  default_recipient_roles?: UserRole[];
  whatsapp_template_name?: string | null;
  sms_dlt_template_id?: string | null;
  message_template?: string;
}

export interface InternalRecipientCandidate {
  user_id: number;
  full_name: string;
  phone: string;
  role: UserRole;
  resolved_from_fallback: boolean;
}

export interface InternalRecipientGroup {
  role: UserRole;
  label: string;
  fallback_to_owner: boolean;
  candidates: InternalRecipientCandidate[];
}

export interface NotificationDispatchPayload {
  event_key: string;
  project_id?: number | null;
  recipient_name: string;
  recipient_phone: string;
  recipient_role?: string | null;
  target_role?: UserRole | null;
  channel_mode?: NotificationChannelMode | null;
  custom_message?: string | null;
  context?: Record<string, string | number | null | undefined>;
  reference_type?: string | null;
  reference_id?: number | null;
}

export interface NotificationLogItem {
  id: number;
  project_id: number | null;
  event_key: string;
  category: NotificationCategory;
  channel_mode: NotificationChannelMode;
  recipient_name: string;
  recipient_phone: string;
  recipient_role: string | null;
  message_text: string;
  whatsapp_url: string | null;
  status: NotificationDeliveryStatus;
  provider_name: string;
  provider_message_id: string | null;
  fallback_used: boolean;
  fallback_reason: string | null;
  error_message: string | null;
  reference_type: string | null;
  reference_id: number | null;
  is_financial: boolean;
  triggered_by_user_id: number | null;
  resent_from_log_id: number | null;
  created_at: string;
}

export interface NotificationDispatchResponse {
  log: NotificationLogItem;
  whatsapp_url: string | null;
  rule_disabled: boolean;
}

export interface NotificationHubBoard {
  provider_mode: string;
  total_count: number;
  sent_count: number;
  fallback_sms_count: number;
  user_whatsapp_count: number;
  failed_count: number;
  logs: NotificationLogItem[];
  rules: NotificationRuleItem[];
}

export type ApprovalBillKind = "contractor" | "vendor";

export interface ApprovalProjectSummary {
  id: number;
  code: string;
  name: string;
}

export interface ApprovalBillItem {
  key: string;
  bill_kind: ApprovalBillKind;
  bill_id: number;
  bill_number: string;
  project_id: number;
  project_code: string;
  project_name: string;
  vendor_id: number;
  vendor_name: string;
  reference_label: string;
  bill_type: string;
  bill_date: string;
  due_date: string | null;
  gross_amount: number;
  deductions_amount: number;
  net_payable: number;
  amount_paid: number;
  balance_remaining: number;
  status: string;
  is_overdue: boolean;
  gate_passed: boolean;
  gate_summary: string | null;
  notes: string | null;
}

export interface ApprovalQueueBoard {
  accessible_projects: ApprovalProjectSummary[];
  selected_project_ids: number[];
  pending_count: number;
  pending_amount: number;
  pending_contractor_count: number;
  pending_vendor_count: number;
  ready_to_pay_count: number;
  ready_to_pay_amount: number;
  overdue_count: number;
  overdue_amount: number;
  items: ApprovalBillItem[];
}

export interface BatchApproveResult {
  approved_count: number;
  approved_keys: string[];
  blocked: {
    bill_kind: ApprovalBillKind;
    bill_id: number;
    bill_number: string;
    detail: string;
  }[];
}

export interface BatchPayPayload {
  bill_kind: ApprovalBillKind;
  vendor_id: number;
  bill_ids: number[];
  payment_date: string;
  payment_mode: string;
  reference_number?: string | null;
  total_amount?: number | null;
  notes?: string | null;
}

export interface BatchPayResult {
  bill_kind: ApprovalBillKind;
  vendor_id: number;
  vendor_name: string;
  payment_mode: string;
  reference_number: string | null;
  total_paid: number;
  bills_paid_count: number;
  payment_numbers: string[];
}

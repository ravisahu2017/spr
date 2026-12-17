"""Default seeded configuration for all 31 SPR Infra Homes ERP notification events."""

from app.db.models.notification_rule import (
    NotificationAudience,
    NotificationCategory,
    NotificationChannelMode,
)

USER_WA = NotificationChannelMode.USER_WHATSAPP.value
SPR_WA_SMS = NotificationChannelMode.SPR_WHATSAPP_WITH_SMS_FALLBACK.value

DEFAULT_NOTIFICATION_RULES: list[dict[str, object]] = [
    # A. Staff Access
    {
        "event_key": "staff_created",
        "title": "New Staff Account Created",
        "category": NotificationCategory.STAFF.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Share portal URL, phone login, and role onboarding details with new staff.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_staff_welcome",
        "sms_dlt_template_id": "DLT-STAFF-01",
        "message_template": (
            "Welcome to SPR Infra Homes ERP, {recipient_name}! "
            "Your {role_label} account is active. Sign in at {portal_url} with mobile {recipient_phone}."
        ),
        "sort_order": 10,
    },
    {
        "event_key": "staff_deactivated",
        "title": "Staff Account Deactivated",
        "category": NotificationCategory.STAFF.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Audit confirmation when a staff member account is deactivated.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_staff_deactivated",
        "sms_dlt_template_id": "DLT-STAFF-02",
        "message_template": (
            "SPR Audit: Portal access for {staff_name} ({role_label}) has been deactivated by {actor_name}."
        ),
        "sort_order": 20,
    },
    {
        "event_key": "internal_team_notice",
        "title": "Internal Team Notice / Custom Update",
        "category": NotificationCategory.STAFF.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Direct internal team message sent to Owner, Project Owner, Accounts Member, or Site Engineer.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_internal_notice",
        "sms_dlt_template_id": "DLT-STAFF-03",
        "message_template": "{custom_message}",
        "sort_order": 25,
    },
    # B. Construction Tracking
    {
        "event_key": "site_progress_logged",
        "title": "Daily Site Progress Logged",
        "category": NotificationCategory.CONSTRUCTION.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Share daily floor progress %, labor headcounts, and photo count with Owner.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_site_progress",
        "sms_dlt_template_id": "DLT-CONST-01",
        "message_template": (
            "SPR Site Update ({project_name}): {milestone_label} updated to {completion_percentage}% "
            "by {engineer_name}. Labor: {labor_total} | Photos: {photo_count}."
        ),
        "sort_order": 30,
    },
    {
        "event_key": "milestone_100_verify",
        "title": "Milestone Reached 100% (Needs Verification)",
        "category": NotificationCategory.CONSTRUCTION.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Prompt Owner to verify a 100% completed construction milestone.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_milestone_verify_req",
        "sms_dlt_template_id": "DLT-CONST-02",
        "message_template": (
            "Action Required ({project_name}): {milestone_label} has reached 100% completion. "
            "Please review photos and Verify in Construction Logs: {portal_url}/construction"
        ),
        "sort_order": 40,
    },
    {
        "event_key": "milestone_verified",
        "title": "Milestone Verified by Owner",
        "category": NotificationCategory.CONSTRUCTION.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Notify Site Team & Accounts that a milestone is locked and unlocked for downstream billing.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_milestone_verified",
        "sms_dlt_template_id": "DLT-CONST-03",
        "message_template": (
            "Verified ({project_name}): {milestone_label} is now locked & verified by {verified_by}."
        ),
        "sort_order": 50,
    },
    {
        "event_key": "daily_site_digest",
        "title": "Evening Site Progress Digest",
        "category": NotificationCategory.CONSTRUCTION.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Cross-project completion %, daily labor total, and pending verifications summary.",
        "default_mode": SPR_WA_SMS,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_daily_site_digest",
        "sms_dlt_template_id": "DLT-CONST-04",
        "message_template": (
            "SPR Evening Digest: {active_projects_count} active project(s), avg completion {avg_completion}%, "
            "labor today {labor_total}, pending verifications {pending_verifications}."
        ),
        "sort_order": 60,
    },
    # C. Material Inventory & Anti-Pilferage
    {
        "event_key": "po_raised",
        "title": "Purchase Order (PO) Raised",
        "category": NotificationCategory.INVENTORY.value,
        "audience": NotificationAudience.VENDOR.value,
        "description": "Share PO number, material, quantity, and site address with vendor or site team.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_po_issued",
        "sms_dlt_template_id": "DLT-INV-01",
        "message_template": (
            "SPR Infra Homes PO {po_number} ({project_name}): {material_name} - {ordered_quantity} {material_unit}. "
            "Expected delivery: {expected_delivery_date}. Site: {plot_address}."
        ),
        "sort_order": 70,
    },
    {
        "event_key": "gate_grn_recorded",
        "title": "Gate GRN Recorded",
        "category": NotificationCategory.INVENTORY.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Prompt Accounts & Owner to verify a newly uploaded Gate GRN challan photo.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_grn_recorded",
        "sms_dlt_template_id": "DLT-INV-02",
        "message_template": (
            "Gate GRN {grn_number} ({project_name}): Received {received_quantity} {material_unit} of {material_name} "
            "(Challan #{challan_number}). Verify challan photo in Material & GRN."
        ),
        "sort_order": 80,
    },
    {
        "event_key": "grn_flagged",
        "title": "Gate GRN Flagged (Discrepancy)",
        "category": NotificationCategory.INVENTORY.value,
        "audience": NotificationAudience.MIXED.value,
        "description": "Alert Owner or Supplier when a Gate GRN is flagged for short or damaged supply.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_grn_flagged",
        "sms_dlt_template_id": "DLT-INV-03",
        "message_template": (
            "GRN Flagged ({project_name}): {grn_number} for {material_name} (Challan #{challan_number}) "
            "flagged for review. Note: {notes}."
        ),
        "sort_order": 90,
    },
    {
        "event_key": "low_stock_alert",
        "title": "Low Stock Alert Triggered",
        "category": NotificationCategory.INVENTORY.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Alert Owner & Accounts when live site stock drops to or below reorder threshold.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_low_stock",
        "sms_dlt_template_id": "DLT-INV-04",
        "message_template": (
            "Low Stock Alert ({project_name}): {material_name} live stock is {live_stock_qty} {material_unit} "
            "(threshold: {threshold_qty} {material_unit}). Please raise a Purchase Order."
        ),
        "sort_order": 100,
    },
    {
        "event_key": "boq_overrun_alert",
        "title": "BOQ Overrun Alert Triggered",
        "category": NotificationCategory.INVENTORY.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Alert Owner when material consumption exceeds BOQ estimated budget quantity.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": False,
        "whatsapp_template_name": "spr_boq_overrun",
        "sms_dlt_template_id": "DLT-INV-05",
        "message_template": (
            "BOQ Overrun Alert ({project_name}): {material_name} consumed {consumed_qty} {material_unit} "
            "vs BOQ estimate {estimated_qty} {material_unit}."
        ),
        "sort_order": 110,
    },
    # D. Contractors & Milestone Payouts
    {
        "event_key": "work_order_issued",
        "title": "Contractor Work Order Issued",
        "category": NotificationCategory.CONTRACTORS.value,
        "audience": NotificationAudience.CONTRACTOR.value,
        "description": "Share work order number, scope, contract value, and retention % with contractor.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_wo_issued",
        "sms_dlt_template_id": "DLT-CON-01",
        "message_template": (
            "SPR Infra Homes Work Order {work_order_number} ({project_name}): Scope - {scope_description}. "
            "Contract Value: ₹{contract_amount} (Retention: {retention_percentage}%)."
        ),
        "sort_order": 120,
    },
    {
        "event_key": "contractor_bill_submitted",
        "title": "Contractor Bill Submitted",
        "category": NotificationCategory.CONTRACTORS.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Prompt Owner to review and approve a contractor bill.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_contractor_bill_sub",
        "sms_dlt_template_id": "DLT-CON-02",
        "message_template": (
            "Contractor Bill {bill_number} ({project_name}) from {contractor_name}: "
            "Net Payable ₹{net_payable}. Gate status: {gate_status}."
        ),
        "sort_order": 130,
    },
    {
        "event_key": "contractor_bill_reviewed",
        "title": "Contractor Bill Approved / Rejected",
        "category": NotificationCategory.CONTRACTORS.value,
        "audience": NotificationAudience.MIXED.value,
        "description": "Notify Accounts & Sales or Contractor when a bill is approved or rejected.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_contractor_bill_rev",
        "sms_dlt_template_id": "DLT-CON-03",
        "message_template": (
            "Contractor Bill {bill_number} ({contractor_name}) has been {decision_status}. "
            "Net Payable: ₹{net_payable}."
        ),
        "sort_order": 140,
    },
    {
        "event_key": "contractor_payout_recorded",
        "title": "Contractor Payout Recorded",
        "category": NotificationCategory.CONTRACTORS.value,
        "audience": NotificationAudience.CONTRACTOR.value,
        "description": "Share payout reference #, amount paid, mode, and remaining bill balance.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_contractor_payout",
        "sms_dlt_template_id": "DLT-CON-04",
        "message_template": (
            "SPR Payout {payment_number} ({project_name}): Paid ₹{amount_paid} via {payment_mode} "
            "against Bill {bill_number}. Ref: {reference_number}."
        ),
        "sort_order": 150,
    },
    # E. Material Vendors & 3-Way Match
    {
        "event_key": "vendor_bill_logged",
        "title": "Vendor Invoice / Advance Logged",
        "category": NotificationCategory.VENDORS.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Prompt Owner to review a 3-way matched supplier bill.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_vendor_bill_log",
        "sms_dlt_template_id": "DLT-VEN-01",
        "message_template": (
            "Vendor Bill {bill_number} ({project_name}) from {vendor_name} (Inv #{vendor_invoice_number}): "
            "Net Payable ₹{net_payable} awaiting Owner approval."
        ),
        "sort_order": 160,
    },
    {
        "event_key": "vendor_bill_reviewed",
        "title": "Vendor Bill Approved / Rejected",
        "category": NotificationCategory.VENDORS.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Notify Accounts & Sales that vendor bill is approved for payment disbursement.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_vendor_bill_rev",
        "sms_dlt_template_id": "DLT-VEN-02",
        "message_template": (
            "Vendor Bill {bill_number} ({vendor_name}) marked {decision_status}. Net Payable: ₹{net_payable}."
        ),
        "sort_order": 170,
    },
    {
        "event_key": "vendor_payment_disbursed",
        "title": "Vendor Payment Disbursed",
        "category": NotificationCategory.VENDORS.value,
        "audience": NotificationAudience.VENDOR.value,
        "description": "Share supplier payment remittance, UTR/cheque ref, and invoice details.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_vendor_payout",
        "sms_dlt_template_id": "DLT-VEN-03",
        "message_template": (
            "SPR Payment Remittance {payment_number}: Paid ₹{amount_paid} via {payment_mode} "
            "for Invoice #{vendor_invoice_number} (Bill {bill_number}). Ref: {reference_number}."
        ),
        "sort_order": 180,
    },
    {
        "event_key": "vendor_credit_overdue",
        "title": "Vendor Credit Term Due / Overdue",
        "category": NotificationCategory.VENDORS.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Alert Owner & Accounts on supplier invoices exceeding credit terms.",
        "default_mode": SPR_WA_SMS,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_vendor_overdue",
        "sms_dlt_template_id": "DLT-VEN-04",
        "message_template": (
            "Vendor Credit Overdue ({project_name}): {vendor_name} Inv #{vendor_invoice_number} "
            "(Due {due_date}) has ₹{balance_remaining} outstanding."
        ),
        "sort_order": 190,
    },
    # F. Unit Sales, Token Holds & Cost Sheets
    {
        "event_key": "unit_token_hold",
        "title": "Unit Placed on Token Hold",
        "category": NotificationCategory.UNIT_SALES.value,
        "audience": NotificationAudience.BUYER.value,
        "description": "Confirm soft token hold and hold expiry time to prospect.",
        "default_mode": SPR_WA_SMS,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_unit_hold",
        "sms_dlt_template_id": "DLT-SLS-01",
        "message_template": (
            "SPR Infra Homes ({project_name}): Unit {unit_number} ({floor_name}) has been placed on "
            "Token Hold for {recipient_name} until {hold_expires_at}."
        ),
        "sort_order": 200,
    },
    {
        "event_key": "hold_expiring_soon",
        "title": "Token Hold Expiring Soon",
        "category": NotificationCategory.UNIT_SALES.value,
        "audience": NotificationAudience.BUYER.value,
        "description": "Remind prospect & Sales team before token hold expires.",
        "default_mode": SPR_WA_SMS,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_hold_expiring",
        "sms_dlt_template_id": "DLT-SLS-02",
        "message_template": (
            "SPR Reminder ({project_name}): Token Hold on Unit {unit_number} expires in {remaining_time}. "
            "Contact SPR Sales to confirm booking."
        ),
        "sort_order": 210,
    },
    {
        "event_key": "hold_auto_expired",
        "title": "Token Hold Auto-Expired",
        "category": NotificationCategory.UNIT_SALES.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Notify Sales & Owner when an expired hold automatically returns a unit to Available.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_hold_expired",
        "sms_dlt_template_id": "DLT-SLS-03",
        "message_template": (
            "Hold Expired ({project_name}): Token Hold on Unit {unit_number} expired and returned to Available."
        ),
        "sort_order": 220,
    },
    {
        "event_key": "unit_booked_sold",
        "title": "Unit Booked / Marked Sold",
        "category": NotificationCategory.UNIT_SALES.value,
        "audience": NotificationAudience.BUYER.value,
        "description": "Confirm official unit booking or possession handover with buyer.",
        "default_mode": SPR_WA_SMS,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_unit_booked_sold",
        "sms_dlt_template_id": "DLT-SLS-04",
        "message_template": (
            "Congratulations {recipient_name}! Unit {unit_number} at {project_name} ({floor_name}) is now {unit_status_label}. "
            "Thank you for choosing SPR Infra Homes."
        ),
        "sort_order": 230,
    },
    {
        "event_key": "cost_sheet_shared",
        "title": "Cost Sheet Quote Shared",
        "category": NotificationCategory.UNIT_SALES.value,
        "audience": NotificationAudience.BUYER.value,
        "description": "Share itemized unit Cost Sheet quote & Total Payable with prospect/buyer.",
        "default_mode": SPR_WA_SMS,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_cost_sheet",
        "sms_dlt_template_id": "DLT-SLS-05",
        "message_template": (
            "SPR Infra Homes Quote {quote_number} ({project_name} - Unit {unit_number}): "
            "Total Payable ₹{total_payable} (incl. GST & charges). Valid until {valid_until}."
        ),
        "sort_order": 240,
    },
    {
        "event_key": "customer_sales_update",
        "title": "Custom Sales Update to Customer",
        "category": NotificationCategory.UNIT_SALES.value,
        "audience": NotificationAudience.BUYER.value,
        "description": "Direct Sales update sent to a real customer/buyer strictly via SPR Official WhatsApp or Direct SMS.",
        "default_mode": SPR_WA_SMS,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_customer_sales_update",
        "sms_dlt_template_id": "DLT-SLS-06",
        "message_template": "{custom_message}",
        "sort_order": 245,
    },
    # G. Buyer Collections, Demand Letters & Receipts
    {
        "event_key": "demand_letter_issued",
        "title": "Payment Demand Letter Generated",
        "category": NotificationCategory.COLLECTIONS.value,
        "audience": NotificationAudience.BUYER.value,
        "description": "Notify buyer of milestone completion, installment due amount, and due date.",
        "default_mode": SPR_WA_SMS,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_demand_letter",
        "sms_dlt_template_id": "DLT-COL-01",
        "message_template": (
            "SPR Demand Notice {demand_number} ({project_name} - Unit {unit_number}): "
            "Milestone '{milestone_label}' completed. Installment Due: ₹{demand_amount} by {due_date}."
        ),
        "sort_order": 250,
    },
    {
        "event_key": "demand_payment_overdue",
        "title": "Demand Payment Due / Overdue Reminder",
        "category": NotificationCategory.COLLECTIONS.value,
        "audience": NotificationAudience.BUYER.value,
        "description": "Follow-up reminder sent to buyer on unpaid or overdue demand letters.",
        "default_mode": SPR_WA_SMS,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_demand_overdue",
        "sms_dlt_template_id": "DLT-COL-02",
        "message_template": (
            "SPR Payment Reminder: Demand {demand_number} for Unit {unit_number} ({project_name}) "
            "has ₹{balance_remaining} due (Due Date: {due_date}). Please remit at earliest."
        ),
        "sort_order": 260,
    },
    {
        "event_key": "payment_receipt_issued",
        "title": "Buyer Payment Recorded (Receipt)",
        "category": NotificationCategory.COLLECTIONS.value,
        "audience": NotificationAudience.BUYER.value,
        "description": "Official numbered payment acknowledgment receipt sent to buyer.",
        "default_mode": SPR_WA_SMS,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_payment_receipt",
        "sms_dlt_template_id": "DLT-COL-03",
        "message_template": (
            "SPR Infra Homes Receipt {receipt_number} ({project_name} - Unit {unit_number}): "
            "Received ₹{amount_received} via {payment_mode} on {payment_date}. Ref: {reference_number}."
        ),
        "sort_order": 270,
    },
    {
        "event_key": "buyer_kyc_missing",
        "title": "Buyer KYC Missing on Booked Unit",
        "category": NotificationCategory.COLLECTIONS.value,
        "audience": NotificationAudience.INTERNAL_TEAM.value,
        "description": "Remind Accounts & Sales to collect PAN/Aadhaar KYC for booked units.",
        "default_mode": USER_WA,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_kyc_missing",
        "sms_dlt_template_id": "DLT-COL-04",
        "message_template": (
            "KYC Pending ({project_name}): Unit {unit_number} is Booked/Sold without Buyer KYC (PAN/Aadhaar). "
            "Update under Buyer Collections."
        ),
        "sort_order": 280,
    },
    # H. Legal Document Center
    {
        "event_key": "legal_doc_shared",
        "title": "Legal Document Ready / Shared",
        "category": NotificationCategory.DOCUMENTS.value,
        "audience": NotificationAudience.BUYER.value,
        "description": "Notify buyer when Bayana Patra, Allotment Letter, BBA, Home Loan NOC, or Possession Letter is ready.",
        "default_mode": SPR_WA_SMS,
        "is_enabled": True,
        "is_financial": True,
        "whatsapp_template_name": "spr_legal_doc",
        "sms_dlt_template_id": "DLT-DOC-01",
        "message_template": (
            "SPR Infra Homes ({project_name} - Unit {unit_number}): Your {document_title} "
            "(#{document_number}, v{version}) dated {issue_date} is ready for review & signature."
        ),
        "sort_order": 290,
    },
]

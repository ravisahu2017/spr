export interface GlossaryEntry {
  term: string;
  title: string;
  summary: string;
}

export const GLOSSARY_TERMS = {
  boq: {
    term: "BOQ",
    title: "Project Material Budget",
    summary:
      "Total material quantity and budget planned for the project. Helps compare planned budget against actual site usage.",
  },
  boq_overrun: {
    term: "Over Budget",
    title: "More Than Planned Budget",
    summary:
      "Warning shown when material received or used on site crosses the planned project budget.",
  },
  po: {
    term: "PO",
    title: "Material Order (Purchase Order)",
    summary:
      "Written order sent to a supplier showing material name, quantity, agreed price, and delivery date.",
  },
  grn: {
    term: "GRN",
    title: "Material Received at Gate",
    summary:
      "Gate entry made with truck slip photo when material arrives. Supplier bills are allowed only after Owner/Accounts approves this gate entry.",
  },
  challan: {
    term: "Challan",
    title: "Delivery Slip / Weight Slip",
    summary:
      "Paper slip brought by the delivery truck showing quantity or weight sent. Photo must be taken at the site gate.",
  },
  three_way_match: {
    term: "Order + Gate Check",
    title: "Bill Matches Order (PO) & Gate Slip (GRN)",
    summary:
      "Safety check before paying a supplier: confirms the billed quantity and rate match our Order (PO) and approved Gate Received slip.",
  },
  gst: {
    term: "GST",
    title: "GST Tax",
    summary:
      "Government tax added on supplier bills or buyer prices (usually 5% for flats, 12% for shops, or 0% if ready to move).",
  },
  tds: {
    term: "TDS",
    title: "Income Tax Cut (TDS)",
    summary:
      "Small tax amount cut from a contractor or supplier bill before paying them, to be deposited with the government.",
  },
  debit_note: {
    term: "Short / Damage Cut",
    title: "Deduction for Damaged or Short Material",
    summary:
      "Money cut from a supplier bill when delivered goods are broken, rejected, or less in weight/quantity.",
  },
  advance_adj: {
    term: "Minus Advance",
    title: "Advance Already Paid",
    summary:
      "Advance money paid earlier that is subtracted from the current bill so it is not paid twice.",
  },
  credit_terms: {
    term: "Payment Due Days",
    title: "Days Allowed to Pay Bill",
    summary:
      "Number of days after the bill date (for example 30 days) before a supplier payment becomes overdue.",
  },
  retention: {
    term: "Security Hold",
    title: "Money Held Back for Quality",
    summary:
      "Small percentage (usually 5%) kept on hold from contractor bills until all work is checked and finished cleanly.",
  },
  milestone_gate: {
    term: "Stage Check",
    title: "Work Stage Must Be 100% Approved",
    summary:
      "Rule that blocks contractor stage bill approval until that floor or work stage reaches 100% and is approved by Owner.",
  },
  ra_bill: {
    term: "RA Bill",
    title: "Running Work Bill",
    summary:
      "Regular bill given by a contractor for the amount of site work completed so far.",
  },
  utr: {
    term: "UTR / Ref #",
    title: "Bank Transfer Number",
    summary:
      "Bank tracking number for NEFT, RTGS, or UPI transfer, saved on payouts and buyer receipts.",
  },
  sba: {
    term: "Total Area",
    title: "Super Built-Up Area (SBA)",
    summary:
      "Total flat area charged to the buyer (inside rooms + walls + balcony + share of stairs/lift).",
  },
  carpet_area: {
    term: "Carpet Area",
    title: "Inside Room Area",
    summary:
      "Actual usable floor space inside the flat walls where you can lay a carpet (excludes outer walls and common lobby).",
  },
  plc: {
    term: "Extra Location Charge",
    title: "Preferential Location Charge (PLC)",
    summary:
      "Extra amount charged for special flats such as corner, park-facing, or main-road flats.",
  },
  token_hold: {
    term: "Token Hold",
    title: "Temporary Flat Hold",
    summary:
      "Keeps a flat reserved for a buyer for a few days while token payment clears. If timer ends, flat opens up again automatically.",
  },
  clp: {
    term: "Work-Wise Plan",
    title: "Construction-Linked Payment Plan (CLP)",
    summary:
      "Payment schedule where buyer installments become due automatically as building floors reach each stage.",
  },
  kyc: {
    term: "Buyer Details",
    title: "Buyer Name & ID Details (KYC)",
    summary:
      "Buyer and joint-buyer phone, PAN, Aadhaar last-4 digits, and address needed for receipts and legal agreements.",
  },
  bayana_patra: {
    term: "Bayana Patra",
    title: "Booking Form & Token Receipt",
    summary:
      "First booking paper given after token money, fixing the flat price and basic terms.",
  },
  allotment_letter: {
    term: "Allotment Letter",
    title: "Official Flat Allotment Paper",
    summary:
      "Letter confirming the flat is allotted to the buyer along with total price and payment schedule.",
  },
  bba: {
    term: "BBA",
    title: "Builder-Buyer Agreement",
    summary:
      "Main sale agreement between builder and buyer covering flat specs, payment dates, and handover terms.",
  },
  bank_noc: {
    term: "Bank Home Loan NOC",
    title: "Builder NOC for Home Loan",
    summary:
      "Letter from builder allowing the buyer's bank to approve a home loan on the flat.",
  },
  possession_letter: {
    term: "Possession Letter",
    title: "Flat Handover & Key Letter",
    summary:
      "Final letter given when handing over flat keys after all buyer payments are cleared.",
  },
  /* Executive Dashboard KPI Tiles */
  kpi_avg_site_work: {
    term: "Average Site Work Done",
    title: "Overall Construction Progress",
    summary:
      "Average work completed across all running (Under Construction) projects, based on every floor stage percentage.",
  },
  kpi_money_spent_budget: {
    term: "Money Spent vs. Budget",
    title: "Total Site Spend Against Plan",
    summary:
      "Total spent on site materials and contractor payouts across all projects, compared with planned material budgets and work orders.",
  },
  kpi_stock_warnings: {
    term: "Stock & Budget Warnings",
    title: "Low Stock, Over Budget & Gate Checks",
    summary:
      "Counts items running low on stock, items crossing planned budget quantity, and gate deliveries still waiting for Owner/Accounts check.",
  },
  kpi_unpaid_bills: {
    term: "Unpaid Bills",
    title: "Pending Contractor & Supplier Bills",
    summary:
      "Total unpaid amount across all contractor and material supplier bills that are waiting for approval or payment.",
  },
  /* Material & Gate Entries KPI Tiles */
  kpi_materials_tracked: {
    term: "Materials Tracked",
    title: "Materials Active on This Site",
    summary:
      "Number of different construction materials that have a budget, order, gate delivery, or usage entry on this project.",
  },
  kpi_low_stock: {
    term: "Low Stock",
    title: "Materials Running Low",
    summary:
      "Number of materials whose current on-site stock has dropped to or below the minimum reorder limit.",
  },
  kpi_over_budget: {
    term: "Over Budget",
    title: "Materials Over Planned Quantity",
    summary:
      "Number of materials where total quantity received at the gate has crossed the planned project budget quantity.",
  },
  kpi_gate_entries_check: {
    term: "Gate Entries to Check",
    title: "Deliveries Waiting for Verification",
    summary:
      "Number of truck deliveries logged at the site gate that still need Owner or Accounts check before supplier billing.",
  },
  /* Contractors & Payments KPI Tiles */
  kpi_active_work_orders: {
    term: "Active Work Orders",
    title: "Running Contractor Contracts",
    summary:
      "Number of active contractor work orders currently running for this project (excluding cancelled orders).",
  },
  kpi_contractor_paid: {
    term: "Total Paid to Contractors",
    title: "Money Already Disbursed",
    summary:
      "Total rupee amount already paid out to contractors for bills and advances on this project.",
  },
  kpi_contractor_retention: {
    term: "Security Hold (Retention)",
    title: "Money Held Back Until Work Finishes",
    summary:
      "Total security amount held back from contractor bills (usually 5%) to ensure work quality until final handover.",
  },
  kpi_contractor_balance: {
    term: "Approved Balance to Pay",
    title: "Ready-to-Pay Contractor Balance",
    summary:
      "Remaining rupee balance left to pay on contractor bills that have already been approved by the Owner.",
  },
  /* Material Suppliers & Bill Payments KPI Tiles */
  kpi_vendor_orders: {
    term: "Material Orders",
    title: "Total Value of Active Orders (PO)",
    summary:
      "Combined rupee value of all active Material Orders (POs) placed with suppliers for this project.",
  },
  kpi_vendor_approved_stock: {
    term: "Approved Gate Stock",
    title: "Value of Checked Gate Deliveries",
    summary:
      "Total rupee value of material deliveries that arrived at the site gate and were checked and approved by Owner or Accounts.",
  },
  kpi_vendor_balance: {
    term: "Balance to Pay",
    title: "Approved Supplier Balance Due",
    summary:
      "Remaining rupee amount to be paid to suppliers on approved bills after deducting payments already made.",
  },
  kpi_vendor_unpaid_overdue: {
    term: "Unpaid / Overdue",
    title: "Open Supplier Bills Count",
    summary:
      "Number of supplier bills still waiting for approval or payment, along with how many have crossed their payment due date.",
  },
  /* Buyer Payments & Reminders KPI Tiles */
  kpi_buyer_total_value: {
    term: "Total Flat Value",
    title: "Total Sale Value of Booked Flats",
    summary:
      "Combined agreed sale price (including extras and GST) of all booked and sold flats/shops in this project.",
  },
  kpi_buyer_received: {
    term: "Received Till Now",
    title: "Total Buyer Payments Collected",
    summary:
      "Total money received from buyers across all recorded payment receipts for this project.",
  },
  kpi_buyer_balance_left: {
    term: "Balance Left",
    title: "Remaining Amount to Collect",
    summary:
      "Total remaining money yet to be collected from buyers (Total Flat Value minus Received Till Now).",
  },
  kpi_buyer_overdue: {
    term: "Overdue Reminders",
    title: "Late Buyer Installments",
    summary:
      "Total unpaid amount from payment reminders whose due date has already passed.",
  },
} as const satisfies Record<string, GlossaryEntry>;

export type GlossaryTermKey = keyof typeof GLOSSARY_TERMS;

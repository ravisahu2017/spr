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
} as const satisfies Record<string, GlossaryEntry>;

export type GlossaryTermKey = keyof typeof GLOSSARY_TERMS;

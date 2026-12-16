export interface GlossaryEntry {
  term: string;
  title: string;
  summary: string;
}

export const GLOSSARY_TERMS = {
  boq: {
    term: "BOQ",
    title: "Bill of Quantities",
    summary:
      "Estimated material quantity and unit cost budgeted for the project. Actual site receipts and consumption are compared against BOQ to spot overruns early.",
  },
  boq_overrun: {
    term: "BOQ Overrun",
    title: "Budgeted Quantity Exceeded",
    summary:
      "Alert raised when total site material received or consumed exceeds the estimated BOQ budget quantity.",
  },
  po: {
    term: "PO",
    title: "Purchase Order",
    summary:
      "Official order issued to a registered supplier specifying material, ordered quantity, agreed unit rate, and expected delivery date.",
  },
  grn: {
    term: "GRN",
    title: "Goods Receipt Note",
    summary:
      "Site gate record logged with a mandatory challan or weighbridge photo when material arrives. Only Verified GRNs count toward supplier billing.",
  },
  challan: {
    term: "Challan",
    title: "Delivery Challan / Weighbridge Slip",
    summary:
      "Transport slip accompanying a truck delivery showing weight or quantity dispatched. Captured at the gate as anti-pilferage proof.",
  },
  three_way_match: {
    term: "3-Way Match",
    title: "PO + Verified GRN + Supplier Invoice",
    summary:
      "Billing check ensuring supplier invoices match Purchase Order rates and Verified Gate GRN quantities—blocking billing on pending, flagged, or unreceived stock.",
  },
  gst: {
    term: "GST",
    title: "Goods & Services Tax",
    summary:
      "Statutory indirect tax added to supplier bills or buyer cost sheets (commonly 5% residential, 12% commercial shops, or 0% ready-to-move).",
  },
  tds: {
    term: "TDS",
    title: "Tax Deducted at Source",
    summary:
      "Income tax withheld from a contractor or vendor bill before payout and deposited with the tax authorities on their behalf.",
  },
  debit_note: {
    term: "Debit Note",
    title: "Deduction for Short or Damaged Supply",
    summary:
      "Amount deducted from a supplier invoice for damaged goods, rejected material, or short-weight deliveries.",
  },
  advance_adj: {
    term: "Advance Adj.",
    title: "Advance Payment Adjustment",
    summary:
      "Prior mobilization or PO advance deducted from the current bill so the advance amount is not paid twice.",
  },
  credit_terms: {
    term: "Credit Terms",
    title: "Agreed Payment Window (Days)",
    summary:
      "Number of days allowed after invoice date (e.g., Net 30 days) before a supplier bill becomes overdue.",
  },
  retention: {
    term: "Retention",
    title: "Retention / Security Deposit Held",
    summary:
      "Percentage (typically 5%) held back from contractor bills as a quality guarantee until work completion and defect-liability sign-off.",
  },
  milestone_gate: {
    term: "Milestone Gate",
    title: "100% Verified Construction Gate",
    summary:
      "Control rule locking contractor tranche bill approval until the linked floor or project construction stage reaches 100% and is Owner-verified.",
  },
  ra_bill: {
    term: "RA Bill",
    title: "Running Account Bill",
    summary:
      "Periodic progress bill submitted by a contractor for measured work completed on site up to the billing date.",
  },
  utr: {
    term: "UTR",
    title: "Unique Transaction Reference",
    summary:
      "Bank-issued tracking ID for NEFT or RTGS transfers, stored on payouts and buyer receipts for audit reconciliation.",
  },
  sba: {
    term: "SBA",
    title: "Super Built-Up Area",
    summary:
      "Total saleable area including carpet area, wall thickness, balconies, and a share of common areas (lobby, stairs, lift)—used to calculate Base Price.",
  },
  carpet_area: {
    term: "Carpet Area",
    title: "Net Usable Floor Area",
    summary:
      "Actual usable interior floor area within the flat walls (excluding exterior walls and common corridors).",
  },
  plc: {
    term: "PLC",
    title: "Preferential Location Charges",
    summary:
      "Additional premium charged for preferred units such as corner, park-facing, main-road-facing, or prime floors.",
  },
  token_hold: {
    term: "Token Hold",
    title: "Timed Soft Reservation",
    summary:
      "Temporary reservation locking an Available unit for a prospect while token payment clears; auto-releases back to Available when the timer expires.",
  },
  clp: {
    term: "CLP",
    title: "Construction-Linked Payment Plan",
    summary:
      "Installment schedule where buyer demand letters become due as construction reaches specific site or floor milestones.",
  },
  kyc: {
    term: "KYC",
    title: "Know Your Customer",
    summary:
      "Primary buyer and co-applicant identity details (mobile, PAN, Aadhaar last-4, email, and postal address) needed for demand letters and legal agreements.",
  },
  bayana_patra: {
    term: "Bayana Patra",
    title: "Booking Form & Token Receipt",
    summary:
      "Initial booking document acknowledging token payment and locking agreed unit terms before formal allotment.",
  },
  allotment_letter: {
    term: "Allotment Letter",
    title: "Formal Unit Allotment Document",
    summary:
      "Official confirmation issuing the unit to the buyer along with total consideration and payment schedule.",
  },
  bba: {
    term: "BBA",
    title: "Builder-Buyer Agreement",
    summary:
      "Comprehensive sale contract defining specifications, payment terms, possession timeline, and obligations for both builder and buyer.",
  },
  bank_noc: {
    term: "Bank Home Loan NOC",
    title: "Builder No Objection Certificate",
    summary:
      "Certificate allowing the buyer's lending bank or HFC to finance the unit and note its mortgage charge.",
  },
  possession_letter: {
    term: "Possession Letter",
    title: "Final Handover & Key Delivery",
    summary:
      "Closing document confirming key handover and physical possession once all dues are settled (or overridden by Owner).",
  },
} as const satisfies Record<string, GlossaryEntry>;

export type GlossaryTermKey = keyof typeof GLOSSARY_TERMS;

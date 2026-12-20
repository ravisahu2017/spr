# PRD: Automated Demand Letters & Buyer Collection Ledger (`[T2.3]`)

**Objective:**  
Connect Sprint 1 construction completion directly to Sprint 2 revenue collection by automatically flagging booked Construction-Linked Payment (CLP) buyers when a linked milestone reaches `100%` completion/verification, generating branded **Payment Demand Letter PDFs**, managing **Buyer KYC** and **split-mode payment collections** (`Cheque`, `NEFT/RTGS`, `UPI`, `Cash`), issuing sequential **Payment Receipt PDFs**, and surfacing overdue balances in `/collections`—while keeping all buyer collection data strictly hidden from `Site Engineer` users.

**User Stories being improved:**  
- `COL-1`: Milestone-Triggered Payment Demand Letters (see [buyer_collections_story.md](../user_stories/buyer_collections_story.md))
- `COL-2`: Buyer KYC & Co-Applicant Profile Management (see [buyer_collections_story.md](../user_stories/buyer_collections_story.md))
- `COL-3`: Split-Mode Buyer Payment Recording (see [buyer_collections_story.md](../user_stories/buyer_collections_story.md))
- `COL-4`: Sequential Numbered Payment Receipt PDFs (see [buyer_collections_story.md](../user_stories/buyer_collections_story.md))
- `COL-5`: Buyer Collection Ledger & Overdue Tracking (see [buyer_collections_story.md](../user_stories/buyer_collections_story.md))

**Acceptance Criteria:**

1. **Construction-to-Collection Milestone Trigger**
   - Given a booked unit has a CLP `UnitPaymentSchedule` installment linked to a Sprint 1 `ProjectMilestone`
   - When that Sprint 1 milestone reaches `100%` completion and is verified by the Owner (or when Accounts/Owner runs the demand check)
   - Then the system flags the corresponding schedule installment as due and creates a `DemandLetter` record (with unique demand number, amount due, and due date)
   - And re-triggering or re-verifying the same milestone never creates duplicate demand letters for the same schedule installment.

2. **Branded Payment Demand Letter PDF Export**
   - Given a `DemandLetter` exists for a booked unit
   - When an Owner or Accounts & Sales user downloads the demand letter (`GET /api/v1/collections/demand-letters/{id}/pdf`)
   - Then the backend returns a valid `application/pdf` branded for **SPR Infra Homes** containing buyer name/address, unit number & project, completed milestone name, installment amount, cumulative received vs. balance due, due date, and payment instructions.

3. **Buyer KYC & Unit Linkage**
   - Given an Owner or Accounts & Sales user registers or updates a `Buyer` profile
   - When entering primary buyer (and optional co-applicant) name, phone, email, PAN, Aadhaar last-4/reference, and residential address linked to a booked unit
   - Then the Buyer KYC record is persisted and linked to the unit for use across Demand Letters, Receipts, and Legal Documents (`[T2.4]`).

4. **Split-Mode Buyer Payment Recording & Overpayment Guard**
   - Given a booked unit has an assigned payment schedule or demand balance
   - When an Owner or Accounts & Sales user records a buyer payment specifying payment date, amount, mode (`cheque`, `neft_rtgs`, `upi`, `cash`), instrument/UTR reference, and bank name
   - Then the system assigns a unique sequential `receipt_number`, updates the unit/schedule received totals, and marks settled demand letters as `partially_paid` or `paid`
   - And negative/zero amounts or payments exceeding remaining unit balance (unless explicitly noted) are rejected with `400 Bad Request`.

5. **Sequential Numbered Payment Receipt PDF**
   - Given a `BuyerPayment` record has been saved
   - When an Owner or Accounts & Sales user clicks `Download Receipt PDF` (`GET /api/v1/collections/payments/{id}/receipt.pdf`)
   - Then the backend returns a valid `application/pdf` displaying the sequential receipt number, payment date, buyer KYC, unit number, split payment mode & UTR/cheque reference, amount in figures & words, and SPR Infra Homes signatory block.

6. **Buyer Collection Ledger UI & Overdue Highlights**
   - Given a project has booked units, demand letters, and recorded payments
   - When an Owner or Accounts & Sales user opens `/collections`
   - Then they see summary KPIs (Total Receivable, Total Collected, Pending Balance, Overdue Amount), a per-buyer/unit ledger highlighting overdue installments, a Demand Letters queue with 1-click PDF download, and a Record Payment modal with instant Receipt PDF download.

7. **Strict RBAC Isolation from Site Engineers**
   - Given a `Site Engineer` is signed in
   - When they view the navigation shell or call any `/api/v1/collections/*` endpoint
   - Then `Buyer Collections` (`/collections`) is hidden in navigation, direct route access shows `Access Restricted`, and all collection/demand/receipt APIs return `403 Forbidden`.

# Buyer Collections & Demand Letters User Stories (`buyer_collections_story.md`)

Domain: **Automated Payment Demand Letters, Buyer KYC & Collection Ledger** (`/collections` — `[T2.3]`).  
Primary Roles: **Owner / Super Admin**, **Accounts & Sales** *(strictly hidden from **Site Engineer** per RBAC confidentiality rules)*.

---

### `COL-1`: Milestone-Triggered Payment Demand Letters
**As an** Owner or Accounts & Sales team member,  
**I want** the system to automatically detect when a Sprint 1 construction milestone reaches `100%` completion (and verification) and flag all booked CLP buyers tied to that milestone so a branded **Payment Demand Letter PDF** can be generated in one click,  
**So that** construction progress converts immediately into timely cash collections with zero manual follow-up gaps.

---

### `COL-2`: Buyer KYC & Co-Applicant Profile Management
**As an** Owner or Accounts & Sales team member,  
**I want** to capture and maintain Buyer (and co-applicant) KYC details—full name, mobile, email, PAN, Aadhaar last-4/reference, residential address, and linked booked unit(s),  
**So that** receipts, demand letters, and legal templates (`[T2.4]`) auto-populate accurately from one verified record.

---

### `COL-3`: Split-Mode Buyer Payment Recording
**As an** Owner or Accounts & Sales team member,  
**I want** to record buyer payments across multiple split modes (`Cheque`, `NEFT/RTGS`, `UPI`, `Cash`) with instrument/UTR reference numbers, bank details, and payment dates against a unit's payment schedule,  
**So that** real-world Indian real estate payment splits are tracked cleanly without off-ledger spreadsheets.

---

### `COL-4`: Sequential Numbered Payment Receipt PDFs
**As an** Owner or Accounts & Sales team member,  
**I want** every recorded buyer payment to receive a sequential, tamper-resistant Receipt Number and generate a branded **Payment Receipt PDF** for immediate download/sharing,  
**So that** buyers receive formal proof of payment and accounts maintain an auditable receipt register.

---

### `COL-5`: Buyer Collection Ledger & Overdue Tracking
**As an** Owner or Accounts & Sales team member,  
**I want** a Buyer Collection Ledger (`/collections`) showing Total Unit Cost, Total Demanded, Total Received, Balance Due, and highlighted overdue installments—while keeping all buyer collections completely hidden from `Site Engineer`,  
**So that** receivables and overdue follow-ups are visible at a glance with strict role confidentiality.

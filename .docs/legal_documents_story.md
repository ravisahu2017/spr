# Legal Document Generation User Stories (`legal_documents_story.md`)

Domain: **Standard Legal Document Generation — 5 Core `.docx` & `.pdf` Templates** (`/documents` — `[T2.4]`).  
Primary Roles: **Owner / Super Admin**, **Accounts & Sales** *(strictly hidden from **Site Engineer** per RBAC confidentiality rules)*.  
Out of Scope: Aadhaar eSign integrations, Sub-Registrar (IGRSUP) portal automation, and stamp duty calculators.

---

### `DOC-1`: Auto-Populated 5 Core Legal Document Templates (`.docx` & `.pdf`)
**As an** Owner or Accounts & Sales team member,  
**I want** to generate editable `.docx` and print-ready `.pdf` versions of SPR Infra Homes' 5 standard documents—**Booking Form & Token Receipt (Bayana Patra)**, **Allotment Letter**, **Builder-Buyer Agreement (BBA)**, **Bank Home Loan NOC**, and **Possession Letter**—auto-populated from live Buyer KYC, Unit dimensions, Cost Sheet totals, and Buyer Payment records,  
**So that** legal paperwork takes seconds instead of hours of error-prone copy-pasting in Word.

---

### `DOC-2`: Document Version History & Audit Register
**As an** Owner or Accounts & Sales team member,  
**I want** every generated document to be logged in a `GeneratedDocument` audit table with document type, version number, buyer/unit reference, generator name, timestamp, and downloadable `.docx`/`.pdf` files,  
**So that** SPR Infra Homes always has a traceable archive of every legal document issued to a buyer or bank.

---

### `DOC-3`: Readiness Guardrails Before Document Generation
**As an** Owner or Accounts & Sales team member,  
**I want** the system to validate that required data is present before generating a template (e.g., Buyer KYC + booked unit for Allotment/BBA, bank name/loan reference for Bank Home Loan NOC, full settlement warning for Possession Letter),  
**So that** incomplete or blank-placeholder legal documents are never accidentally handed to buyers or banks.

---

### `DOC-4`: Strict RBAC Isolation from Site Engineers
**As an** Owner / Super Admin,  
**I want** the Legal Document Center (`/documents`) and all document generation/download APIs to be hidden from and blocked (`403 Forbidden`) for `Site Engineer` users,  
**So that** buyer agreements, financial terms, and KYC details remain strictly confidential.

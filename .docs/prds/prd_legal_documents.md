# PRD: Standard Legal Document Generation — 5 Core Templates (`[T2.4]`)

**Objective:**  
Provide **Owner** and **Accounts & Sales** users with a Legal Document Center (`/documents`) that auto-populates and generates editable `.docx` and print-ready `.pdf` versions of SPR Infra Homes' 5 standard real-estate documents—**Booking Form & Token Receipt (Bayana Patra)**, **Allotment Letter**, **Builder-Buyer Agreement (BBA)**, **Bank Home Loan NOC**, and **Possession Letter**—from live Buyer KYC, Unit, Cost Sheet, and Payment records, tracked in a versioned `GeneratedDocument` audit register, while staying strictly hidden from `Site Engineer` users.

**User Stories being improved:**  
- `DOC-1`: Auto-Populated 5 Core Legal Document Templates (`.docx` & `.pdf`) (see [legal_documents_story.md](../user_stories/legal_documents_story.md))
- `DOC-2`: Document Version History & Audit Register (see [legal_documents_story.md](../user_stories/legal_documents_story.md))
- `DOC-3`: Readiness Guardrails Before Document Generation (see [legal_documents_story.md](../user_stories/legal_documents_story.md))
- `DOC-4`: Strict RBAC Isolation from Site Engineers (see [legal_documents_story.md](../user_stories/legal_documents_story.md))

**Acceptance Criteria:**

1. **5 Core Legal Templates in `.docx` & `.pdf`**
   - Given a booked/held unit has Buyer KYC, Cost Sheet, and Payment data
   - When an Owner or Accounts & Sales user selects any of the 5 core templates:
     - `bayana_patra` (*Booking Form & Token Receipt / Bayana Patra*)
     - `allotment_letter` (*Allotment Letter*)
     - `bba` (*Builder-Buyer Agreement*)
     - `bank_noc` (*Bank Home Loan NOC*)
     - `possession_letter` (*Possession Letter*)
   - Then the backend generates both a `.docx` file (via `python-docx`) and a `.pdf` file auto-populated with SPR Infra Homes project details, Buyer/Co-Applicant KYC, Unit number/floor/carpet & super built-up area/facing, Cost Sheet total & payment schedule, and recorded payment receipts
   - And both files are stored persistently via `StorageService`.

2. **Readiness Guardrails Before Generation**
   - Given a user requests generation of a legal template for a unit
   - When mandatory prerequisites are missing:
     - No Buyer KYC linked to the unit -> reject with `400 Bad Request`
     - `allotment_letter`, `bba`, `bank_noc`, or `possession_letter` requested on an `available` (unbooked) unit -> reject with `400 Bad Request`
     - `bank_noc` requested without bank name / branch / loan reference input -> reject with `400 Bad Request`
     - `possession_letter` requested while outstanding balance > 0 -> surface an explicit balance warning (or require Owner override flag)
   - Then incomplete or invalid legal documents cannot be issued accidentally.

3. **Versioned Document Audit Register & Authenticated Downloads**
   - Given a legal document is generated for a unit
   - When saved to the `GeneratedDocument` table
   - Then it records `document_type`, incremental `version` per `(unit_id, document_type)`, `unit_id`, `buyer_id`, `generated_by_user_id`, `generated_at`, and `.docx` / `.pdf` storage keys
   - And Owner / Accounts & Sales can list generation history and download `.docx` (`application/vnd.openxmlformats-officedocument.wordprocessingml.document`) or `.pdf` (`application/pdf`) via authenticated endpoints.

4. **Strict Out-of-Scope Enforcement**
   - Given the Legal Document Center is implemented
   - When reviewing features and dependencies
   - Then no Aadhaar eSign integration, no Sub-Registrar (IGRSUP) portal automation, and no stamp duty calculator are implemented.

5. **Strict RBAC Isolation from Site Engineers**
   - Given a `Site Engineer` is signed in
   - When they view the navigation shell or call any `/api/v1/documents/*` endpoint
   - Then `Legal Documents` (`/documents`) is hidden in navigation, direct route access shows `Access Restricted`, and all document generation/history/download endpoints return `403 Forbidden`.

# Central Notifications Module User Stories & Communication Map (`notifications_story.md`)

Domain: **Central Notification Engine** — Unified communication hub supporting **3 delivery modes** across all **SPR Infra Homes ERP** workflows:
1. **`spr_whatsapp_with_sms_fallback`** — Message via **SPR Official WhatsApp** (with automatic fallback to **SMS** if WhatsApp fails).
2. **`user_whatsapp`** — Message via **Portal User's Own WhatsApp** *(Default for all internal team / system-user communications via pre-filled WhatsApp Web / Mobile deep-link)*.
3. **`sms`** — Message via **SMS** directly.

Primary Roles: **Owner / Super Admin** (full provider config, event rules, templates & logs), **Accounts & Sales** (buyer/vendor/contractor communication logs, 1-click send & resend), **Site Engineer** (sends/receives site-relevant messages only; zero financial/sales visibility).

**Out of Scope:** Mobile OTP sign-in is **not needed** — anyone needing portal access contacts the Owner, who creates their login directly in **Staff & Roles** (`/users`).

---

## Part 1: User Stories

### `NOTIF-1`: Central 3-Mode Notification Dispatcher
**As an** Owner / Super Admin,  
**I want** a single centralized `NotificationService` supporting **3 delivery modes** — `SPR WhatsApp (with SMS fallback)`, `Portal User's WhatsApp`, and `SMS` — backed by pluggable providers (Meta WhatsApp Cloud API / Gupshup / MSG91 + SMS gateway + Mock/Log mode for local dev),  
**So that** every ERP module dispatches communications through one consistent engine without hardcoding provider calls.

---

### `NOTIF-2`: Owner Event Rules & Channel Selection
**As an** Owner / Super Admin,  
**I want** a **Notifications Settings** panel where I can enable/disable each event rule, pick its default delivery mode (`SPR WhatsApp + SMS fallback`, `User's WhatsApp`, or `SMS`), and map official WhatsApp / DLT SMS template IDs,  
**So that** internal team communications default to zero-cost **User's WhatsApp** while official buyer/high-priority alerts can use **SPR WhatsApp + SMS fallback** or **SMS**.

---

### `NOTIF-3`: Zero-Cost Internal Team Messaging via Portal User's WhatsApp
**As a** signed-in staff member (`Owner`, `Site Engineer`, or `Accounts & Sales`),  
**I want** internal notifications (and any rule set to `User's WhatsApp`) to generate a pre-filled WhatsApp message targeting the recipient's phone (`https://wa.me/91<phone>?text=...`) that opens in my own WhatsApp Web / mobile app in one tap and logs the communication in the ERP,  
**So that** daily internal coordination happens effortlessly on WhatsApp without API charges or manual typing.

---

### `NOTIF-4`: Automatic SPR WhatsApp with SMS Fallback for Official Communications
**As an** Owner or Accounts & Sales team member,  
**I want** official buyer-facing or critical alerts configured as `SPR WhatsApp (with SMS fallback)` to dispatch automatically via SPR Infra Homes' WhatsApp Business account and automatically fall back to SMS if WhatsApp delivery fails,  
**So that** important communications (Demand Letters, Payment Receipts, Cost Sheets, Low Stock/BOQ Overruns) are reliably delivered.

---

### `NOTIF-5`: 1-Click Mode Override & Document Sharing
**As an** Owner or Accounts & Sales team member,  
**I want** a **Send Notification / Share** action on Cost Sheets, Payment Demand Letters, Payment Receipts, Purchase Orders, and Legal Documents (`.pdf`) allowing me to pick any of the 3 modes (`SPR WhatsApp + SMS fallback`, `User's WhatsApp`, or `SMS`) on the spot,  
**So that** I can either send officially from SPR or message a buyer/vendor directly from my own WhatsApp depending on the situation.

---

### `NOTIF-6`: Non-Blocking Dispatch, Delivery Audit Log & Resend
**As an** Owner or Accounts & Sales team member,  
**I want** automated dispatches to never block core ERP saves if an external provider is slow, and every communication (across all 3 modes) to be recorded in `notification_logs` (`queued`, `sent`, `fallback_sms_sent`, `opened_in_user_whatsapp`, `failed`, provider message ID, error reason) with 1-click **Resend**,  
**So that** there is a complete audit trail of who was notified, when, and via which channel.

---

### `NOTIF-7`: Scheduled Reminders & Daily Owner Digest
**As an** Owner / Super Admin,  
**I want** optional scheduled reminders for expiring Unit Token Holds, upcoming/overdue Buyer Demand Letters, overdue Vendor Credit Terms, and an evening Daily Site Progress Digest,  
**So that** follow-ups and site oversight happen consistently on schedule.

---

### `NOTIF-8`: Strict RBAC & Confidentiality on Notification Logs & Settings
**As an** Owner / Super Admin,  
**I want** `Site Engineer` users to be blocked from viewing buyer sales/collection/pricing notifications or contractor/vendor payout notifications, and only `Owner` to modify provider configuration or event channel rules,  
**So that** financial confidentiality holds across both ERP screens and communication logs.

---

### `NOTIF-9`: Internal Recipient Role Targeting with Owner Fallback (`[T4.2]`)
**As a** staff member or Owner configuring internal alerts,  
**I want** to target specific internal roles (`Owner`, `Accounts Member`, `Project Owner`, `Site Engineer`) in both event rules and 1-click send modals—automatically falling back to the primary `Owner` when a project has no dedicated `Project Owner` assigned,  
**So that** internal updates always reach the exact person responsible for that project.

---

### `NOTIF-10`: Strict Official-Only Channel Policy for Customer Communications (`[T4.3]`)
**As an** Owner / Super Admin,  
**I want** all buyer/prospect-facing notifications (`Cost Sheets`, `Token Holds`, `Bookings`, `Demand Letters`, `Payment Receipts`, `Legal Documents`, and custom `customer_sales_update` messages) to be strictly restricted to **Official SPR WhatsApp (with SMS fallback)** or **Direct SMS**—disallowing **Portal User's Personal WhatsApp** at both API and UI layers,  
**So that** every customer communication goes out under SPR Infra Homes' official brand and remains centrally auditable.

---

## Part 2: Complete Map of Communication Touchpoints Across All ERP Flows

> **Default Rule:** Internal team / system-user communications default to **`User's WhatsApp`**. Official buyer-facing communications default to **`SPR WhatsApp (SMS fallback)`**. Every rule can be switched between all 3 modes by the Owner.

### A. Staff Access (`user_service`)
| # | Trigger Event | Recipient(s) | Default Mode | Mode | Key Details Sent |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | **New Staff Account Created by Owner** | New Staff | `User's WhatsApp` | On-Demand / Auto-Prompt | Welcome, role, portal URL, login credentials/instructions |
| 2 | **Staff Account Deactivated** | Owner (Audit) | `User's WhatsApp` | Optional | Confirmation of revoked access |

### B. Construction Tracking (`construction_service`)
| # | Trigger Event | Recipient(s) | Default Mode | Mode | Key Details Sent |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 3 | **Daily Site Progress Logged** | Owner | `User's WhatsApp` | On-Demand / Digest | Project, floor, stage %, labor headcount, photo count |
| 4 | **Milestone Hits `100%` (Needs Verification)** | Owner | `User's WhatsApp` | Prompt / Auto | Project, floor, stage name + link to verify |
| 5 | **Milestone Verified by Owner** | Accounts & Sales, Site Engineer | `User's WhatsApp` | Prompt / Auto | Milestone locked; contractor tranches & buyer CLP demands unlocked |
| 6 | **Evening Site Progress Digest** | Owner | `SPR WhatsApp (SMS fallback)` | Scheduled (Optional) | Cross-project completion %, total labor, pending verifications |

### C. Material Inventory & Anti-Pilferage (`inventory_service`)
| # | Trigger Event | Recipient(s) | Default Mode | Mode | Key Details Sent |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 7 | **Purchase Order (PO) Raised** | Material Vendor *(full)*; Site Engineer *(no rate)* | `User's WhatsApp` | On-Demand / Auto | PO #, project site address, material, qty, expected delivery date *(rates hidden from Engineer)* |
| 8 | **Gate GRN Recorded** | Accounts & Sales, Owner | `User's WhatsApp` | Prompt / Auto | GRN #, PO #, material, received qty, challan # (prompt to verify photo) |
| 9 | **Gate GRN Flagged** | Owner, Material Vendor | `User's WhatsApp` | Prompt / Auto | GRN #, challan #, discrepancy/short-supply note |
| 10 | **Low Stock Alert Triggered** | Owner, Accounts & Sales | `User's WhatsApp` | Prompt / Auto | Project, material, live stock vs. reorder threshold |
| 11 | **BOQ Overrun Alert Triggered** | Owner | `User's WhatsApp` | Prompt / Auto | Project, material, consumed qty vs. BOQ estimated qty |

### D. Contractors & Milestone Payouts (`contractor_service`)
| # | Trigger Event | Recipient(s) | Default Mode | Mode | Key Details Sent |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 12 | **Work Order Issued** | Contractor | `User's WhatsApp` | On-Demand | WO #, project, scope, contract value, retention % |
| 13 | **Contractor Bill Submitted** | Owner | `User's WhatsApp` | Prompt / Auto | Bill #, contractor, net payable, Milestone Gate status (`Passed` / `Locked`) |
| 14 | **Contractor Bill Approved / Rejected** | Accounts & Sales, Contractor | `User's WhatsApp` | Prompt / Auto | Bill #, status, approved net payable |
| 15 | **Contractor Payout Recorded** | Contractor, Owner | `User's WhatsApp` | On-Demand / Auto | Payment #, amount paid, mode, UTR/cheque ref, remaining balance |

### E. Material Vendors & 3-Way Match (`vendor_service`)
| # | Trigger Event | Recipient(s) | Default Mode | Mode | Key Details Sent |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 16 | **Vendor Invoice / PO Advance Logged** | Owner | `User's WhatsApp` | Prompt / Auto | Bill #, vendor, invoice #, net payable, 3-way GRN match summary |
| 17 | **Vendor Bill Approved / Rejected** | Accounts & Sales | `User's WhatsApp` | Prompt / Auto | Bill #, status, ready for disbursement |
| 18 | **Vendor Payment Disbursed** | Material Vendor, Owner | `User's WhatsApp` | On-Demand / Auto | Payment #, invoice #, amount paid, UTR/cheque ref, outstanding due |
| 19 | **Vendor Credit Term Due / Overdue** | Owner, Accounts & Sales | `SPR WhatsApp (SMS fallback)` | Scheduled (Optional) | Vendor name, invoice #, due date, overdue amount |

### F. Unit Sales, Token Holds, Cost Sheets & Payment Plans (`unit_service`, `sales_service`)
| # | Trigger Event | Recipient(s) | Default Mode | Mode | Key Details Sent |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 20 | **Unit Placed on Token Hold** | Prospect, Owner | `SPR WhatsApp (SMS fallback)` *(Prospect)* · `User's WhatsApp` *(Owner)* | Auto / On-Demand | Project, unit #, hold expiry date & time |
| 21 | **Token Hold Expiring Soon (e.g. 6h left)** | Accounts & Sales, Prospect | `SPR WhatsApp (SMS fallback)` | Scheduled (Optional) | Unit #, remaining time before auto-release |
| 22 | **Token Hold Auto-Expired** | Accounts & Sales, Owner | `User's WhatsApp` | Auto / Prompt | Unit # reverted to `Available` |
| 23 | **Unit Booked / Marked Sold** | Buyer *(SPR WA)*, Owner *(User WA)* | `SPR WhatsApp (SMS fallback)` | Auto / On-Demand | Booking / handover confirmation with unit # & project |
| 24 | **Cost Sheet Quote Shared** | Prospect / Buyer | `SPR WhatsApp (SMS fallback)` / `User's WhatsApp` | On-Demand (1-Click) | Branded **Cost Sheet PDF** / itemized Total Payable summary |

### G. Buyer Collections, Demand Letters & Receipts (`collection_service`)
| # | Trigger Event | Recipient(s) | Default Mode | Mode | Key Details Sent |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 25 | **Payment Demand Letter Generated** | Buyer (Primary + Co-Applicant) | `SPR WhatsApp (SMS fallback)` | Auto / On-Demand | Milestone reached, installment due, due date, bank details + **Demand Letter PDF** |
| 26 | **Demand Payment Due / Overdue Reminder** | Buyer; Summary to Owner & Sales | `SPR WhatsApp (SMS fallback)` | Scheduled (Optional) | Demand #, amount due, days overdue |
| 27 | **Buyer Payment Recorded (Receipt)** | Buyer *(SPR WA)*, Owner *(User WA)* | `SPR WhatsApp (SMS fallback)` | Auto / On-Demand | Sequential Receipt #, amount, split mode, UTR/cheque ref, balance + **Receipt PDF** |
| 28 | **Buyer KYC Missing on Booked Unit** | Accounts & Sales | `User's WhatsApp` | Prompt / Reminder | Unit # booked without PAN/Aadhaar KYC |

### H. Legal Document Center (`document_service`)
| # | Trigger Event | Recipient(s) | Default Mode | Mode | Key Details Sent |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 29 | **Legal Document Ready / Shared** (*Bayana Patra*, *Allotment Letter*, *BBA*, *Bank Home Loan NOC*, *Possession Letter*) | Buyer | `SPR WhatsApp (SMS fallback)` / `User's WhatsApp` | On-Demand (1-Click) | Document type, version, unit #, and PDF / ready-for-signature notice |

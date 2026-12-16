# Staff Authentication & RBAC User Stories (`auth_rbac_story.md`)

Domain: **Staff Portal Sign-In, User Directory & Role-Based Access Control (RBAC)**.  
Primary Roles: **Owner / Super Admin**, **Site Engineer**, **Accounts & Sales**.

---

### `AUTH-1`: Secure Staff Portal Sign-In & Session Lifecycle
**As a** staff member (`Owner`, `Site Engineer`, or `Accounts & Sales`),  
**I want** to sign in with my registered mobile number and password to receive an authenticated session cookie/token, and sign out cleanly when finished,  
**So that** only authorized SPR Infra Homes personnel can access operational and financial ERP data.

---

### `AUTH-2`: Owner-Managed Staff Directory & Project Assignments
**As an** Owner / Super Admin,  
**I want** to create, edit, assign projects to, and activate/deactivate staff accounts from the `Staff & RBAC` directory (`/users`),  
**So that** new site engineers or sales/accounts staff can be onboarded quickly and former staff lose portal access immediately without deleting historical audit logs.

---

### `AUTH-3`: Owner Self-Lockout Protection
**As an** Owner / Super Admin,  
**I want** the system to prevent me from deactivating my own account or removing the last active Owner role,  
**So that** SPR Infra Homes can never accidentally lock itself out of administrative control.

---

### `AUTH-4`: Strict Financial Confidentiality for Site Engineers
**As an** Owner / Super Admin,  
**I want** `Site Engineer` accounts to be blocked from viewing buyer sale prices, profit margins, PO unit rates, contractor/vendor payouts, unit sales inventory, and buyer collections,  
**So that** sensitive commercial and financial data remains strictly confidential to Owner and Accounts & Sales.

---

### `AUTH-5`: Site Log Integrity Guard for Accounts & Sales
**As an** Owner / Super Admin,  
**I want** `Accounts & Sales` accounts to be prevented from altering verified site engineering logs or deleting audit trails,  
**So that** physical construction progress records remain trustworthy for milestone-gated payouts and buyer demand letters.

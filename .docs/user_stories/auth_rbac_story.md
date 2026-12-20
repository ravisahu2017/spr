# Staff Authentication & RBAC User Stories (`auth_rbac_story.md`)

Domain: **Staff Portal Sign-In, User Directory & Role-Based Access Control (RBAC)**.  
Primary Roles: **Owner / Super Admin**, **Project Owner**, **Site Engineer**, **Accounts & Sales**.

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

---

### `AUTH-6`: Edit Existing Staff User Access, Role & Project Scope
**As an** Owner / Super Admin,  
**I want** to edit an existing user's access — including their Role (`Owner / Super Admin`, `Project Owner`, `Site Engineer`, `Accounts & Sales`), Assigned Projects, Active/Inactive status, profile details, and optional password reset — directly from **Staff & Roles** (`/users`),  
**So that** when team responsibilities change (for example, promoting a Site Engineer to Project Owner or moving staff between projects), access updates immediately without recreating accounts or breaking audit history.

**Acceptance Criteria:**
- **Edit Access UI (`/users`):** Every staff row in the Staff Directory includes an **Edit Access** action (Owner-only) opening an editor pre-populated with current Name, Mobile, Email, Role, Assigned Projects, Active status, and an optional Password reset field.
- **Role-Based Project Scoping:** Switching a user to `Project Owner` requires selecting at least one assigned project; `Site Engineer` allows optional project scoping; `Owner` and `Accounts & Sales` grant company-wide access (`assigned_project_ids` cleared/ignored).
- **Guardrails & Session Sync:** Owner cannot demote or deactivate their own account (`self-lockout guard`) or leave zero active Owners. When a user's Role, Assigned Projects, Active status, or Password changes, active `UserSession` records for that user are revoked/refreshed so stale permissions do not persist.

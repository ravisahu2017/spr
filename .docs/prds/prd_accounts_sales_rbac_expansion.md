# PRD: Grant `Accounts & Sales` Project Setup & Guarded Staff Management (`[T5.3]`)

**Objective:**  
Empower `Accounts & Sales` staff to manage **Projects & Building Floors** (`/projects`) and onboard/manage non-Owner staff accounts in **Staff & Roles** (`/users`) while enforcing strict privilege-escalation guardrails so `Accounts & Sales` can never create, promote anyone to, edit, reset passwords for, or deactivate `Owner` accounts.

**User Stories being improved:**  
- `AUTH-8`: Delegated Project Setup & Guarded Staff Management for Accounts & Sales (see [auth_rbac_story.md](../user_stories/auth_rbac_story.md))
- `PRJ-1` / `PRJ-2` / `PRJ-3`: Multi-Project & Building Floor Hierarchy Setup (see [projects_floors_story.md](../user_stories/projects_floors_story.md))

**Acceptance Criteria:**

1. **Project & Building Floor Setup Access for `Accounts & Sales`**
   - Given an `Accounts & Sales` user is signed in
   - When they create, edit, or delete a Project or add/delete a `BuildingFloor` via `/projects` or `/api/v1/projects/*`
   - Then the operation succeeds identically to `Owner` permissions
   - And `Site Engineer` users remain blocked (`403 Forbidden`) from mutating projects or floors.

2. **Guarded Staff & Roles Management (`/users`)**
   - Given an `Accounts & Sales` user is signed in
   - When they open **Staff & Roles** (`/users`) or call `/api/v1/users`
   - Then they can list staff, create new `Site Engineer`, `Project Owner`, and `Accounts & Sales` accounts, and edit/deactivate non-Owner staff (with automatic session revocation on access changes).

3. **Strict Privilege-Escalation Protection on `Owner` Accounts**
   - Given an `Accounts & Sales` user is signed in
   - When they attempt via UI or API to:
     - create a user with `role = owner`
     - promote an existing user to `role = owner`
     - edit, reset password for, or deactivate an existing `owner` account
   - Then the backend rejects the request with `403 Forbidden`
   - And the `/users` UI hides the `Owner` role option and hides **Edit Access** / **Deactivate** buttons on `Owner` rows for non-Owner users.

4. **Remaining Maker-Checker & Financial Boundaries Preserved**
   - Given an `Accounts & Sales` user is signed in
   - When accessing Owner-only approvals or admin screens
   - Then Contractor/Vendor bill approvals, Owner Executive Dashboard (`/api/v1/dashboard/owner`), Master Data (`/masters`), Notification Rules edits, and FAQ mutations remain strictly restricted.

# PRD: Action-Oriented In-App FAQ & How-To Guide (`[T2.5]`)

**Objective:**  
Add a dedicated, role-aware **Help / FAQ** section (`/faq`) in the authenticated staff portal that helps **Owner**, **Site Engineer**, and **Accounts & Sales** users quickly learn and execute real actions across SPR Infra Homes ERP (Sprint 1 + Sprint 2 workflows), complete with search, module filters, step-by-step instructions, and direct navigation links to the target action screens.

**User Stories being improved:**  
- `FAQ-1`: Step-by-Step Action Guides for Every ERP Workflow (see [faq_story.md](../user_stories/faq_story.md))
- `FAQ-2`: Instant Keyword Search & Module Filtering (see [faq_story.md](../user_stories/faq_story.md))
- `FAQ-3`: Direct Deep-Link Action Jump (see [faq_story.md](../user_stories/faq_story.md))
- `FAQ-4`: Role-Aware Visibility & Owner FAQ Management (see [faq_story.md](../user_stories/faq_story.md))

**Acceptance Criteria:**

1. **Dedicated Navigation Entry & Action-Oriented FAQ Catalog**
   - Given any authenticated staff member (`Owner`, `Site Engineer`, or `Accounts & Sales`) is signed in
   - When they view the navigation shell
   - Then a `Help & FAQ` (`/faq`) entry is accessible from the sidebar/mobile menu
   - And opening `/faq` displays categorized, expandable FAQ items written as actionable questions with numbered step-by-step instructions (covering Construction Logs, Gate GRN & Stock Consumption, Contractor Milestone Gates, Vendor 3-Way Match, Unit Holds/Bookings, Cost Sheets, Buyer Collections, Legal Docs, and Staff Access).

2. **Keyword Search & Module Filter**
   - Given the user is on `/faq`
   - When they enter a search query (e.g., `"GRN"`, `"hold"`, `"milestone"`) or select a module chip (e.g., `Material & GRN`)
   - Then only matching FAQ cards are displayed immediately
   - And clearing the search/filter restores all FAQs permitted for that user's role.

3. **Direct Action Deep-Links**
   - Given an FAQ item pertains to an actionable ERP screen (e.g., *"How do I record a Gate GRN with a challan photo?"*)
   - When the user expands that FAQ item
   - Then the card displays the step-by-step instructions alongside a clickable action link/button (e.g., `Go to Material & GRN ->` linking to `/inventory`) that navigates directly to that module.

4. **Strict RBAC Filtering of FAQ Content**
   - Given a `Site Engineer` is signed in
   - When they fetch or view `/faq`
   - Then only FAQs tagged for `site_engineer` (Construction Logs, Material & GRN delivery/consumption, Projects overview, Account basics) are returned by the API and shown in the UI
   - And FAQs covering Contractor/Vendor payouts, Unit Sales pricing, Buyer Collections, Legal Documents, or Staff RBAC management are excluded
   - And no deep-links pointing to restricted routes (`/contractors`, `/vendors`, `/inventory-sales`, `/collections`, `/documents`, `/users`) are shown to `Site Engineer`.

5. **Owner-Only Custom FAQ Management**
   - Given an `Owner / Super Admin` is signed in
   - When they create, edit, or deactivate an internal SOP/FAQ entry (specifying question, category, target roles, steps, and optional action route)
   - Then the updated FAQ entry persists in PostgreSQL and immediately reflects on `/faq` for the targeted roles
   - And `Site Engineer` and `Accounts & Sales` users receive `403 Forbidden` if attempting to mutate FAQ entries.

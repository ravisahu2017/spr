# SPR Infra Homes — Real Estate Operations & Sales ERP

End-to-end construction control, anti-pilferage material inventory, separate contractor & vendor procurement-to-pay, live unit inventory matrix, cost sheet & payment plan engine, automated buyer demand letters & receipts, legal document generation (`.docx`/`.pdf`), configurable master data, action-oriented Help & FAQ, and 3-mode WhatsApp/SMS notifications for **SPR Infra Homes** (Ghaziabad, Uttar Pradesh).

## Project Documentation & Progress

- **[Developer Task Backlog (`.docs/tasks.md`)](./.docs/tasks.md)** — Sprint 1–5 tabular task breakdown, statuses, deliverables, and Git commit titles.
- **[Client-Facing Feature Log (`.docs/client_facing_features.md`)](./.docs/client_facing_features.md)** — Non-technical business progress summary for SPR Infra Homes.
- **Database Schema (`.docs/db_definitions/`):** [ASCII ER Diagram (`db_er_diagram.txt`)](./.docs/db_definitions/db_er_diagram.txt) · [Full DB Definition (`db_definition.md`)](./.docs/db_definitions/db_definition.md)
- **User Stories (`.docs/user_stories/`):** [Auth & RBAC](./.docs/user_stories/auth_rbac_story.md) · [Projects & Floors](./.docs/user_stories/projects_floors_story.md) · [Construction](./.docs/user_stories/construction_tracker_story.md) · [Material Inventory](./.docs/user_stories/material_inventory_story.md) · [Contractors](./.docs/user_stories/contractor_story.md) · [Vendors](./.docs/user_stories/vendor_story.md) · [Owner Dashboard](./.docs/user_stories/owner_dashboard_story.md) · [Unit Inventory](./.docs/user_stories/unit_inventory_story.md) · [Cost Sheets & Plans](./.docs/user_stories/cost_sheet_payment_plan_story.md) · [Buyer Collections](./.docs/user_stories/buyer_collections_story.md) · [Legal Documents](./.docs/user_stories/legal_documents_story.md) · [Help & FAQ](./.docs/user_stories/faq_story.md) · [Master Data](./.docs/user_stories/master_data_story.md) · [UX & Navigation](./.docs/user_stories/ux_navigation_story.md) · [Notifications](./.docs/user_stories/notifications_story.md)
- **PRDs & QA (`.docs/prds/`):** [Separate Contractors Tab](./.docs/prds/prd_separate_contractors_tab.md) · [Dedicated Vendors Tab](./.docs/prds/prd_dedicated_vendors_tab.md) · [Unit Inventory Matrix](./.docs/prds/prd_unit_inventory_matrix.md) · [Cost Sheets & Plans](./.docs/prds/prd_cost_sheet_payment_plan.md) · [Buyer Collections](./.docs/prds/prd_buyer_collections.md) · [Legal Documents](./.docs/prds/prd_legal_documents.md) · [Action FAQ](./.docs/prds/prd_action_faq.md) · [UI Polish & QA Fixes](./.docs/prds/prd_ui_polish_and_qa_fixes.md) · [Notifications Hub](./.docs/prds/prd_notifications.md) · [Accounts & Sales RBAC Expansion](./.docs/prds/prd_accounts_sales_rbac_expansion.md) · [Multi-Item Purchase Orders](./.docs/prds/prd_multi_item_purchase_orders.md) · [E2E Test Workflows](./.docs/e2e_test_workflows.md)
- **[Project Proposal (`spr_proposal_v2.pdf`)](./spr_proposal_v2.pdf)** — Original SOW, deliverables, and RBAC matrix.
- **Engineering & Deployment Guides:** [Root `AGENTS.md`](./AGENTS.md) · [Backend `AGENTS.md`](./backend/AGENTS.md) · [Frontend `AGENTS.md`](./frontend/AGENTS.md) · [Frontend Themes (`THEMES.md`)](./frontend/THEMES.md) · [Cloud Deployment (`deploy/README.md`)](./deploy/README.md)

---

## Architecture

- **`backend/`** — FastAPI (Python 3.12), SQLAlchemy 2.0 ORM, Alembic migrations, PostgreSQL 16, containerized via Docker (`linux/arm64` & `linux/amd64`).
- **`frontend/`** — Next.js 16 (App Router), React 19, TypeScript 5, Tailwind CSS v4.
- **`deploy/`** — Production & staging OCI `linux/arm64` Docker Compose, Caddy auto-HTTPS, Nginx config, one-command deploy & 14-day backup scripts.

---

## Quick Start (Docker)

```bash
# Start PostgreSQL, FastAPI backend, and Next.js frontend + run migrations & seed
./dev.sh
```

Or manage services with `make`:

```bash
make up        # Build and start all containers in background
make migrate   # Apply Alembic database migrations
make seed      # Idempotently seed Ghaziabad projects, materials, units, FAQs & rules
make test      # Run backend pytest suite and frontend ESLint
make logs      # Tail container logs
make down      # Stop all containers
```

### Local Endpoints

| Service | URL / Address | Notes |
| :--- | :--- | :--- |
| **Frontend** | `http://localhost:3000` | Public "Coming Soon" page (`/`) & Staff Portal (`/auth`) |
| **Backend API** | `http://localhost:8000` | Swagger docs at `http://localhost:8000/docs` |
| **PostgreSQL** | `localhost:5432` | Database: `spr_infra_erp` · User: `spr_admin` · Password: `spr_dev_password` *(see `.env.example`)* |

### Development Seed Accounts (`APP_ENV=development`)

| Role | Mobile | Password | Notes |
| :--- | :--- | :--- | :--- |
| **Owner / Super Admin** | `9999000001` | `owner123` | Full access, approvals, Master Data, Staff & Roles, Notification Rules |
| **Site Engineer** | `9999000002` | `engineer123` | Construction logs, Gate GRNs & consumption (pricing/sales hidden) |
| **Accounts & Sales** | `9999000003` | `sales123` | Procurement, Contractors/Vendors, Unit Sales, Collections & Legal Docs |

*(Additional **Project Owner** accounts scoped to specific projects can be created or promoted by the Owner via **Staff & Roles** `/users`.)*

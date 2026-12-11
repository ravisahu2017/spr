# SPR Infra Homes — Real Estate Operations & Sales ERP

End-to-end construction control, anti-pilferage material inventory, live unit inventory matrix, and automated legal documentation platform for **SPR Infra Homes** (Ghaziabad, Uttar Pradesh).

## Project Documentation & Progress

- **[Developer Task Backlog (`.docs/tasks.md`)](./.docs/tasks.md)** — Sprint 1 & Sprint 2 tabular task breakdown, statuses, deliverables, and Git commit titles.
- **[Client-Facing Feature Log (`.docs/client_facing_features.md`)](./.docs/client_facing_features.md)** — Non-technical business progress summary for SPR Infra Homes.
- **User Stories & PRDs (`.docs/`):** [Contractor Stories](./.docs/contractor_story.md) · [Vendor Stories](./.docs/vendor_story.md) · [PRD: Separate Contractors Tab](./.docs/prd_separate_contractors_tab.md) · [PRD: Dedicated Vendors Tab](./.docs/prd_dedicated_vendors_tab.md)
- **[Project Proposal (`spr_proposal_v2.pdf`)](./spr_proposal_v2.pdf)** — Scope of work, Sprint 1 & Sprint 2 deliverables, and RBAC matrix.
- **Engineering Guidelines:** [Root `AGENTS.md`](./AGENTS.md) · [Backend `AGENTS.md`](./backend/AGENTS.md) · [Frontend `AGENTS.md`](./frontend/AGENTS.md) · [Frontend Themes (`THEMES.md`)](./frontend/THEMES.md)

---

## Architecture

- **`backend/`** — FastAPI (Python 3.12), SQLAlchemy ORM, Alembic migrations, PostgreSQL 16, containerized via Docker (`linux/arm64` & `linux/amd64`).
- **`frontend/`** — Next.js 16 (App Router), React 19, TypeScript 5, Tailwind CSS v4.

---

## Quick Start (Docker)

```bash
# Start PostgreSQL, FastAPI backend, and Next.js frontend + run migrations
./dev.sh
```

Or manage services with `make`:

```bash
make up        # Build and start all containers in background
make migrate   # Apply Alembic database migrations
make test      # Run backend pytest suite and frontend ESLint
make logs      # Tail container logs
make down      # Stop all containers
```

### Local Endpoints

| Service | URL / Address | Notes |
| :--- | :--- | :--- |
| **Frontend** | `http://localhost:3000` | Public website (`/`) & Staff Portal (`/auth`) |
| **Backend API** | `http://localhost:8000` | Swagger docs at `http://localhost:8000/docs` |
| **PostgreSQL** | `localhost:5432` | Database: `spr_infra_erp` · User: `spr_admin` · Password: `spr_dev_password` *(see `.env.example`)* |

### Development Seed Accounts (`APP_ENV=development`)

| Role | Mobile | Password |
| :--- | :--- | :--- |
| **Owner / Super Admin** | `9999000001` | `owner123` |
| **Site Engineer** | `9999000002` | `engineer123` |
| **Accounts & Sales** | `9999000003` | `sales123` |

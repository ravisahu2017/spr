# SPR Infra Homes — Theme System (`THEMES.md`)

The frontend uses a dual-theme semantic token system defined in [`src/theme/themes.ts`](./src/theme/themes.ts) and mapped into Tailwind CSS v4 utilities in [`src/app/globals.css`](./src/app/globals.css).

## Active Presets

- **`spr-website`**: Warm architectural limestone (`#F7F5F0` page), deep slate inverse (`#14202B`), and terracotta accent (`#B8561A`) for the public landing experience (`/`).
- **`spr-employees`**: High-contrast **Warm Charcoal + Burnt Terracotta** ERP workspace (`#F6F5F2` warm off-white page, `#1C1917` deep warm charcoal sidebar and table headers, `#C2410C` burnt terracotta active nav & primary CTAs, plus 2-tier high-contrast KPI cards) for sign-in (`/auth`) and authenticated ERP modules (`(loggedIn)/`).

## Two-Tier KPI Highlight System (`<KpiCard />`)

Use [`src/components/ui/KpiCard.tsx`](./src/components/ui/KpiCard.tsx) for metric strips so financial figures pop immediately:

- **Tier 1 — Solid Financial Hero Cards** (white bold `tabular-nums` on rich semantic gradients):
  - `solid-emerald`: Collections, Verified GRN Value, Booked/Sold Value (`--spr-kpi-emerald-from` → `--spr-kpi-emerald-to`)
  - `solid-terracotta`: Spend to Date, Outstanding Payables, Pending Approvals/Payouts (`--spr-kpi-terracotta-from` → `--spr-kpi-terracotta-to`)
  - `solid-indigo`: Estimated Budget, Total PO Value, Total Receivable (`--spr-kpi-indigo-from` → `--spr-kpi-indigo-to`)
- **Tier 2 — Soft-Tinted Operational & Alert Cards** (colored border + status dot + bold dark `tabular-nums`):
  - `tint-error`, `tint-warning`, `tint-success`, `tint-indigo`, and `neutral`

## Semantic Utility Mapping

| Role | Tailwind Utility | CSS Variable |
| :--- | :--- | :--- |
| Page background | `bg-spr-page` | `--spr-page` |
| Card / panel surface | `bg-spr-surface` | `--spr-surface` |
| Subtle fill / hover / input surface | `bg-spr-subtle` | `--spr-subtle` |
| Elevated popover / dropdown | `bg-spr-elevated` | `--spr-elevated` |
| High-contrast inverse surface | `bg-spr-inverse` | `--spr-inverse` |
| Sidebar background / nested card / border | `bg-spr-sidebar`, `bg-spr-sidebar-surface`, `border-spr-sidebar-border` | `--spr-sidebar`, `--spr-sidebar-surface`, `--spr-sidebar-border` |
| Sidebar text / muted labels | `text-spr-sidebar-text`, `text-spr-sidebar-muted` | `--spr-sidebar-text`, `--spr-sidebar-muted` |
| Dark table header & label text | `bg-spr-table-header`, `text-spr-table-header-text` | `--spr-table-header`, `--spr-table-header-text` |
| Brand accent button / active nav pill | `bg-spr-accent`, `hover:bg-spr-accent-hover` | `--spr-accent` |
| Primary text | `text-spr-text-primary` | `--spr-text-primary` |
| Secondary text | `text-spr-text-secondary` | `--spr-text-secondary` |
| Muted / placeholder text | `text-spr-text-muted` | `--spr-text-muted` |
| Inverse text | `text-spr-text-inverse` | `--spr-text-inverse` |
| Link text | `text-spr-text-link` | `--spr-text-link` |
| Standard border | `border-spr-border` | `--spr-border` |
| Status indicators | `*-spr-success`, `*-spr-warning`, `*-spr-error`, `*-spr-info` | `--spr-success`, etc. |
| Soft-tinted KPI surfaces | `bg-spr-tint-{error,warning,success,indigo}-bg`, `border-spr-tint-*-border`, `text-spr-tint-*-label`, `text-spr-tint-*-value` | `--spr-tint-*` |

# SPR Infra Homes — Theme System (`THEMES.md`)

The frontend uses a dual-theme semantic token system defined in [`src/theme/themes.ts`](./src/theme/themes.ts) and mapped into Tailwind CSS v4 utilities in [`src/app/globals.css`](./src/app/globals.css).

## Active Presets

- **`spr-website`**: Warm architectural limestone (`#F7F5F0` page), deep slate inverse (`#14202B`), and terracotta accent (`#B8561A`) for the public landing experience (`/`).
- **`spr-employees`**: Crisp operational workspace (`#F3F5F7` page), deep blueprint slate inverse (`#0F1B26`), and amber-terracotta accent (`#C05A1B`) for sign-in (`/auth`) and authenticated ERP modules (`(loggedIn)/`).

## Semantic Utility Mapping

| Role | Tailwind Utility | CSS Variable |
| :--- | :--- | :--- |
| Page background | `bg-spr-page` | `--spr-page` |
| Card / panel / sidebar surface | `bg-spr-surface` | `--spr-surface` |
| Subtle fill / hover / input surface | `bg-spr-subtle` | `--spr-subtle` |
| Elevated popover / dropdown | `bg-spr-elevated` | `--spr-elevated` |
| High-contrast inverse surface | `bg-spr-inverse` | `--spr-inverse` |
| Brand accent button / badge | `bg-spr-accent`, `hover:bg-spr-accent-hover` | `--spr-accent` |
| Primary text | `text-spr-text-primary` | `--spr-text-primary` |
| Secondary text | `text-spr-text-secondary` | `--spr-text-secondary` |
| Muted / placeholder text | `text-spr-text-muted` | `--spr-text-muted` |
| Inverse text | `text-spr-text-inverse` | `--spr-text-inverse` |
| Link text | `text-spr-text-link` | `--spr-text-link` |
| Standard border | `border-spr-border` | `--spr-border` |
| Status indicators | `*-spr-success`, `*-spr-warning`, `*-spr-error`, `*-spr-info` | `--spr-success`, etc. |

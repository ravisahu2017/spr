# Frontend Agent Guidelines (`spr homes frontend`)

This document defines the architecture, conventions, styling rules, and development practices for AI agents working in the `/` directory.

---

## 1. Tech Stack Overview

- **Framework**: Next.js 16 (App Router)
- **Library**: React 19 (Server Components by default, `'use client'` only when interactive)
- **Language**: TypeScript 5 (Strict Mode enabled)
- **Styling**: Tailwind CSS v4 (`@import "tailwindcss";`), PostCSS
- **Icons**: `lucide-react`
- **Animations**: `framer-motion`
- **Path Alias**: `@/*` maps to `./src/*`

---

## 2. Directory Structure & Architecture

```text
frontend/
├── src/
│   ├── app/                      # Next.js App Router
│   │   ├── (loggedIn)/           # Authenticated route group
│   │   │   ├── layout.tsx        # Server-side auth check via session_token cookie
│   │   │   └── loggedInShell.tsx # Client-side shell (sidebar, navigation, theme provider)
│   │   ├── auth/                 # Sign-in & authentication flows
│   │   ├── globals.css           # Tailwind v4 imports, CSS variables, global styles
│   │   ├── layout.tsx            # Root HTML layout & font definitions (Geist Sans/Mono)
│   │   └── page.tsx              # Public landing page entry
│   ├── components/               # Reusable UI components
│   ├── controllers/              # Business logic & controller classes
│   ├── models/                   # TypeScript interfaces, types, and mock data
│   ├── theme/                    # Theme configuration and presets (themes.ts)
│   └── utils/                    # API client, streaming client, and utility functions
├── public/                       # Static assets
├── THEMES.md                     # Theme system documentation
└── package.json                  # Scripts and dependencies
```

---

## 3. Theming & Styling Guidelines

The application uses a dual-theme architecture defined in [`src/theme/themes.ts`](./src/theme/themes.ts):
- **Website Theme (`spr-website`)**: Used for the public landing page.
- **Agent Theme (`spr-employees`)**: Used for sign-in, onboarding, and authenticated workflows (`(loggedIn)`).

### Core Theme Rules
1. **Use Semantic Theme Classes**: Never hardcode arbitrary hex colors (e.g., `#1e293b`) or standard Tailwind color utilities (e.g., `bg-blue-600`) for primary UI surfaces and text.
2. **Background Roles**:
   - `bg-spr-page`: Main background of the page / screen.
   - `bg-spr-surface`: Card, modal, panel, and sidebar surfaces.
   - `bg-spr-subtle`: Subtle secondary backgrounds, hover states, input fields.
   - `bg-spr-elevated`: Popovers, dropdowns, floating elements.
   - `bg-spr-inverse`: High-contrast inverse backgrounds.
   - `bg-spr-accent` / `hover:bg-spr-accent-hover`: Primary brand call-to-action surfaces.
3. **Text Roles**:
   - `text-spr-text-primary`: Primary body and heading text.
   - `text-spr-text-secondary`: Secondary captions, subheadings.
   - `text-spr-text-muted`: Placeholder text, inactive hints.
   - `text-spr-text-inverse`: Contrast text over inverse/accent backgrounds.
   - `text-spr-text-link`: Clickable hyperlinks and interactive text.
4. **Border Role**:
   - `border-spr-border`: Standard borders across cards, dividers, and inputs.
5. **Theme Variables**:
   - For custom widths or styling, reference CSS variables:
     - `max-w-[var(--theme-content-width)]`
     - `var(--theme-spacing-unit)`
     - `var(--theme-radius-large)`
     - `var(--theme-shadow-medium)`
6. **Status Colors**: Keep purposeful status colors (`*-spr-success`, `*-spr-warning`, `*-spr-error`, `*-spr-info`) distinct from brand colors so their meaning remains clear.

---

## 4. Component & Code Conventions

1. **React Server Components (RSC) vs Client Components**:
   - Next.js App Router defaults to Server Components.
   - Add `'use client';` at the top of a file **only** if the component uses React hooks (`useState`, `useEffect`), browser APIs (`localStorage`, `window`), or event listeners.
   - Keep client components as leaf nodes whenever possible.
2. **TypeScript & Typing**:
   - Prefer explicit type definitions over `any`.
   - Place shared data contracts, DTOs, and schemas in [`src/models/models.ts`](./src/models/models.ts).
   - Define component props interfaces clearly (e.g., `interface ButtonProps { ... }`).
3. **Icons**:
   - Import icons from `lucide-react` (e.g., `import { ChevronRight, FileText } from 'lucide-react';`).
4. **Error Handling**:
   - Wrap complex interactive subtrees in `<ErrorBoundary>` (located in [`src/components/ErrorBoundary.tsx`](./src/components/ErrorBoundary.tsx)).
   - Provide graceful fallback UI when API calls or async actions fail.

---

## 5. API & Authentication Patterns

1. **API Client**:
   - Always use `backendApi` from [`src/utils/api.ts`](./src/utils/api.ts) for communicating with the backend services.
   - For SSE or streaming responses, use helpers from [`src/utils/streamingApi.ts`](./src/utils/streamingApi.ts).
2. **Authentication Flow**:
   - Server-side routes in `app/(loggedIn)/layout.tsx` inspect the `session_token` cookie and redirect unauthenticated users to `/auth`.
   - Client-side API requests automatically attach the session token and user headers (`X-API-Key`, `X-User-Name`, `Authorization`, `X-Session-Token`) from `localStorage` inside `ApiService.getHeaders()`.
   - When logging out, clear all session tokens from `localStorage` and redirect to `/auth`.

---

## 6. Verification & Quality Commands

When making changes to frontend code, verify before completing the task:

```bash
# Run ESLint to ensure code passes lint checks
npm run lint

# Run Next.js build to verify TypeScript types and build integrity
npm run build
```

import { ThemeName } from "@/models/models";

export interface ThemeTokens {
  "--spr-page": string;
  "--spr-surface": string;
  "--spr-subtle": string;
  "--spr-elevated": string;
  "--spr-inverse": string;
  "--spr-accent": string;
  "--spr-accent-hover": string;
  "--spr-text-primary": string;
  "--spr-text-secondary": string;
  "--spr-text-muted": string;
  "--spr-text-inverse": string;
  "--spr-text-link": string;
  "--spr-border": string;
  "--spr-success": string;
  "--spr-warning": string;
  "--spr-error": string;
  "--spr-info": string;
  "--theme-content-width": string;
  "--theme-spacing-unit": string;
  "--theme-radius-large": string;
  "--theme-shadow-medium": string;
}

export const SPR_THEMES: Record<ThemeName, ThemeTokens> = {
  "spr-website": {
    "--spr-page": "#F7F5F0",
    "--spr-surface": "#FFFFFF",
    "--spr-subtle": "#EDE8DF",
    "--spr-elevated": "#FFFDF9",
    "--spr-inverse": "#14202B",
    "--spr-accent": "#B8561A",
    "--spr-accent-hover": "#9A4512",
    "--spr-text-primary": "#16202A",
    "--spr-text-secondary": "#475569",
    "--spr-text-muted": "#64748B",
    "--spr-text-inverse": "#F8FAFC",
    "--spr-text-link": "#B8561A",
    "--spr-border": "#DFD8CC",
    "--spr-success": "#15803D",
    "--spr-warning": "#B45309",
    "--spr-error": "#B91C1C",
    "--spr-info": "#0369A1",
    "--theme-content-width": "1240px",
    "--theme-spacing-unit": "1rem",
    "--theme-radius-large": "1rem",
    "--theme-shadow-medium": "0 10px 30px -12px rgba(20, 32, 43, 0.14)",
  },
  "spr-employees": {
    "--spr-page": "#F3F5F7",
    "--spr-surface": "#FFFFFF",
    "--spr-subtle": "#E9EEF3",
    "--spr-elevated": "#FFFFFF",
    "--spr-inverse": "#0F1B26",
    "--spr-accent": "#C05A1B",
    "--spr-accent-hover": "#A34A14",
    "--spr-text-primary": "#0F172A",
    "--spr-text-secondary": "#475569",
    "--spr-text-muted": "#64748B",
    "--spr-text-inverse": "#F8FAFC",
    "--spr-text-link": "#1D4ED8",
    "--spr-border": "#D8E0E8",
    "--spr-success": "#16A34A",
    "--spr-warning": "#D97706",
    "--spr-error": "#DC2626",
    "--spr-info": "#0284C7",
    "--theme-content-width": "1400px",
    "--theme-spacing-unit": "1rem",
    "--theme-radius-large": "0.875rem",
    "--theme-shadow-medium": "0 8px 24px -10px rgba(15, 27, 38, 0.12)",
  },
};

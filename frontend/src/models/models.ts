export type UserRole = "owner" | "site_engineer" | "accounts_sales";

export type ThemeName = "spr-website" | "spr-employees";

export interface HealthStatus {
  status: "ok" | "degraded" | string;
  environment: string;
  database: string;
  storage_backend: string;
  storage_ready: boolean;
}

export interface ApiErrorPayload {
  detail?: string;
  message?: string;
}

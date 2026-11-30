export type UserRole = "owner" | "site_engineer" | "accounts_sales";

export type ThemeName = "spr-website" | "spr-employees";

export interface HealthStatus {
  status: "ok" | "degraded" | string;
  environment: string;
  database: string;
  storage_backend: string;
  storage_ready: boolean;
}

export interface RoleCapabilities {
  can_view_sales_pricing: boolean;
  can_view_profit_margins: boolean;
  can_manage_users: boolean;
  can_log_site_progress: boolean;
  can_modify_verified_site_logs: boolean;
  can_delete_audit_trails: boolean;
  can_manage_pos: boolean;
  can_verify_grn: boolean;
  can_manage_unit_inventory: boolean;
  can_manage_collections: boolean;
}

export interface StaffUser {
  id: number;
  full_name: string;
  phone: string;
  email: string | null;
  role: UserRole;
  assigned_project_ids: number[];
  is_active: boolean;
  capabilities: RoleCapabilities;
  created_at: string;
}

export interface LoginPayload {
  phone: string;
  password: string;
}

export interface AuthSession {
  session_token: string;
  expires_at: string;
  user: StaffUser;
}

export interface CreateUserPayload {
  full_name: string;
  phone: string;
  email?: string | null;
  role: UserRole;
  password: string;
  assigned_project_ids?: number[];
  is_active?: boolean;
}

export interface UpdateUserPayload {
  full_name?: string;
  email?: string | null;
  role?: UserRole;
  password?: string;
  assigned_project_ids?: number[];
  is_active?: boolean;
}

export interface ApiErrorPayload {
  detail?: string;
  message?: string;
}

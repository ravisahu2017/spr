export type UserRole = "owner" | "site_engineer" | "accounts_sales";

export type ThemeName = "spr-website" | "spr-employees";

export type ProjectStatus = "planning" | "under_construction" | "completed";

export type FloorType =
  | "stilt_basement"
  | "ground_shops"
  | "residential_floor"
  | "terrace";

export interface BuildingFloor {
  id: number;
  project_id: number;
  name: string;
  floor_type: FloorType;
  floor_number: number;
  sort_order: number;
  total_units_planned: number;
  notes: string | null;
  created_at: string;
}

export interface ProjectSummary {
  id: number;
  name: string;
  code: string;
  plot_address: string;
  total_plot_area_sqft: number;
  total_floors: number;
  start_date: string | null;
  target_completion_date: string | null;
  status: ProjectStatus;
  description: string | null;
  floor_count: number;
  created_at: string;
}

export interface ProjectDetail extends ProjectSummary {
  floors: BuildingFloor[];
}

export interface CreateProjectPayload {
  name: string;
  code: string;
  plot_address: string;
  total_plot_area_sqft: number;
  total_floors: number;
  start_date?: string | null;
  target_completion_date?: string | null;
  status: ProjectStatus;
  description?: string | null;
  auto_generate_floors: boolean;
  include_stilt_basement: boolean;
  include_ground_shops: boolean;
  default_units_per_floor: number;
}

export interface UpdateProjectPayload {
  name?: string;
  plot_address?: string;
  total_plot_area_sqft?: number;
  total_floors?: number;
  start_date?: string | null;
  target_completion_date?: string | null;
  status?: ProjectStatus;
  description?: string | null;
}

export interface CreateBuildingFloorPayload {
  name: string;
  floor_type: FloorType;
  floor_number: number;
  sort_order: number;
  total_units_planned: number;
  notes?: string | null;
}

export type StageScope = "project" | "floor";

export type MilestoneStatus = "not_started" | "in_progress" | "completed";

export interface ProjectMilestone {
  id: number;
  project_id: number;
  floor_id: number | null;
  floor_name: string | null;
  floor_number: number | null;
  stage_id: number;
  stage_name: string;
  scope: StageScope;
  sequence_order: number;
  completion_percentage: number;
  status: MilestoneStatus;
  completed_at: string | null;
  is_verified: boolean;
  verified_by_user_id: number | null;
  verified_at: string | null;
}

export interface SitePhoto {
  id: number;
  progress_log_id: number;
  project_id: number;
  milestone_id: number;
  original_filename: string;
  content_type: string;
  caption: string | null;
  captured_at: string;
  image_url: string;
}

export interface SiteProgressLog {
  id: number;
  project_id: number;
  milestone_id: number;
  stage_name: string;
  floor_name: string | null;
  logged_by_user_id: number;
  logged_by_name: string;
  log_date: string;
  completion_percentage: number;
  masons_count: number;
  helpers_count: number;
  electricians_count: number;
  plumbers_count: number;
  notes: string | null;
  photos: SitePhoto[];
  created_at: string;
}

export interface ProjectConstructionBoard {
  project_id: number;
  project_name: string;
  project_code: string;
  overall_completion_percentage: number;
  total_milestones: number;
  completed_milestones: number;
  in_progress_milestones: number;
  milestones: ProjectMilestone[];
  recent_logs: SiteProgressLog[];
}

export interface SiteProgressLogCreatePayload {
  milestone_id: number;
  log_date: string;
  completion_percentage: number;
  masons_count: number;
  helpers_count: number;
  electricians_count: number;
  plumbers_count: number;
  notes?: string | null;
}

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

import {
  AuthSession,
  CreateUserPayload,
  LoginPayload,
  StaffUser,
  UpdateUserPayload,
} from "@/models/models";
import { backendApi } from "@/utils/api";

export async function loginStaff(payload: LoginPayload): Promise<AuthSession> {
  return backendApi.post<AuthSession>("/api/v1/auth/login", payload);
}

export async function logoutStaff(): Promise<void> {
  try {
    await backendApi.post<{ logged_out: boolean }>("/api/v1/auth/logout");
  } catch {
    // Clear local session regardless of network errors
  }
}

export async function fetchCurrentUserServer(
  sessionToken: string
): Promise<StaffUser | null> {
  try {
    return await backendApi.get<StaffUser>("/api/v1/auth/me", {
      headers: {
        Authorization: `Bearer ${sessionToken}`,
        "X-Session-Token": sessionToken,
      },
      cache: "no-store",
    });
  } catch {
    return null;
  }
}

export async function fetchUsers(sessionToken?: string): Promise<StaffUser[]> {
  return backendApi.get<StaffUser[]>("/api/v1/users", {
    headers: sessionToken
      ? {
          Authorization: `Bearer ${sessionToken}`,
          "X-Session-Token": sessionToken,
        }
      : undefined,
    cache: "no-store",
  });
}

export async function createStaffUser(
  payload: CreateUserPayload
): Promise<StaffUser> {
  return backendApi.post<StaffUser>("/api/v1/users", payload);
}

export async function updateStaffUser(
  userId: number,
  payload: UpdateUserPayload
): Promise<StaffUser> {
  return backendApi.patch<StaffUser>(`/api/v1/users/${userId}`, payload);
}

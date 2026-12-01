import { OwnerDashboardData } from "@/models/models";
import { backendApi } from "@/utils/api";

export async function fetchOwnerDashboard(
  sessionToken?: string
): Promise<OwnerDashboardData> {
  return backendApi.get<OwnerDashboardData>("/api/v1/dashboard/owner", {
    headers: sessionToken
      ? {
          Authorization: `Bearer ${sessionToken}`,
          "X-Session-Token": sessionToken,
        }
      : undefined,
    cache: "no-store",
  });
}

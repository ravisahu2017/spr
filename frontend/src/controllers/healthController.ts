import { HealthStatus } from "@/models/models";
import { backendApi } from "@/utils/api";

export async function fetchBackendHealth(): Promise<HealthStatus | null> {
  try {
    return await backendApi.get<HealthStatus>("/api/v1/health", {
      cache: "no-store",
    });
  } catch {
    return null;
  }
}

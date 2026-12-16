import {
  MasterCategory,
  MasterOption,
  MasterOptionCreatePayload,
  MasterOptionUpdatePayload,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchMasterOptions(
  filters?: {
    category?: MasterCategory;
    includeInactive?: boolean;
  },
  sessionToken?: string
): Promise<MasterOption[]> {
  const params = new URLSearchParams();
  if (filters?.category) params.set("category", filters.category);
  if (filters?.includeInactive) params.set("include_inactive", "true");
  const qs = params.toString();
  const path = qs ? `/api/v1/masters/options?${qs}` : "/api/v1/masters/options";

  return backendApi.get<MasterOption[]>(path, {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function createMasterOption(
  payload: MasterOptionCreatePayload
): Promise<MasterOption> {
  return backendApi.post<MasterOption>("/api/v1/masters/options", payload);
}

export async function updateMasterOption(
  optionId: number,
  payload: MasterOptionUpdatePayload
): Promise<MasterOption> {
  return backendApi.patch<MasterOption>(
    `/api/v1/masters/options/${optionId}`,
    payload
  );
}

export async function deleteMasterOption(optionId: number): Promise<void> {
  await backendApi.delete<void>(`/api/v1/masters/options/${optionId}`);
}

export function optionsByCategory(
  options: MasterOption[],
  category: MasterCategory
): MasterOption[] {
  return options
    .filter((item) => item.category === category && item.is_active)
    .sort((a, b) => a.sort_order - b.sort_order || a.id - b.id);
}

export function optionLabel(
  options: MasterOption[],
  category: MasterCategory,
  code: string,
  fallbackMap?: Record<string, string>
): string {
  const match = options.find(
    (item) => item.category === category && item.code === code
  );
  if (match) return match.label;
  if (fallbackMap && fallbackMap[code]) return fallbackMap[code];
  return code
    .replace(/_/g, " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

import {
  BatchCreateUnitsPayload,
  CreateUnitPayload,
  ProjectUnitMatrix,
  UnitHoldPayload,
  UnitItem,
  UnitStatus,
  UnitTransitionPayload,
  UnitType,
  UpdateUnitPayload,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchProjectUnitMatrix(
  projectId: number,
  filters?: {
    status?: UnitStatus;
    unitType?: UnitType;
    facing?: string;
  },
  sessionToken?: string
): Promise<ProjectUnitMatrix> {
  const params = new URLSearchParams();
  if (filters?.status) params.set("status", filters.status);
  if (filters?.unitType) params.set("unit_type", filters.unitType);
  if (filters?.facing) params.set("facing", filters.facing);
  const qs = params.toString();
  const path = qs
    ? `/api/v1/units/projects/${projectId}?${qs}`
    : `/api/v1/units/projects/${projectId}`;

  return backendApi.get<ProjectUnitMatrix>(path, {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function createUnit(
  projectId: number,
  payload: CreateUnitPayload
): Promise<UnitItem> {
  return backendApi.post<UnitItem>(
    `/api/v1/units/projects/${projectId}`,
    payload
  );
}

export async function batchCreateUnits(
  projectId: number,
  payload: BatchCreateUnitsPayload
): Promise<UnitItem[]> {
  return backendApi.post<UnitItem[]>(
    `/api/v1/units/projects/${projectId}/batch`,
    payload
  );
}

export async function updateUnit(
  unitId: number,
  payload: UpdateUnitPayload
): Promise<UnitItem> {
  return backendApi.patch<UnitItem>(`/api/v1/units/${unitId}`, payload);
}

export async function deleteUnit(unitId: number): Promise<void> {
  return backendApi.delete<void>(`/api/v1/units/${unitId}`);
}

export async function holdUnit(
  unitId: number,
  payload: UnitHoldPayload
): Promise<UnitItem> {
  return backendApi.post<UnitItem>(`/api/v1/units/${unitId}/hold`, payload);
}

export async function releaseUnitHold(unitId: number): Promise<UnitItem> {
  return backendApi.post<UnitItem>(`/api/v1/units/${unitId}/release-hold`);
}

export async function transitionUnitStatus(
  unitId: number,
  payload: UnitTransitionPayload
): Promise<UnitItem> {
  return backendApi.post<UnitItem>(
    `/api/v1/units/${unitId}/transition`,
    payload
  );
}

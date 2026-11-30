import {
  BuildingFloor,
  CreateBuildingFloorPayload,
  CreateProjectPayload,
  ProjectDetail,
  ProjectSummary,
  UpdateProjectPayload,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchProjects(
  sessionToken?: string
): Promise<ProjectSummary[]> {
  return backendApi.get<ProjectSummary[]>("/api/v1/projects", {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function fetchProjectDetail(
  projectId: number,
  sessionToken?: string
): Promise<ProjectDetail> {
  return backendApi.get<ProjectDetail>(`/api/v1/projects/${projectId}`, {
    headers: serverHeaders(sessionToken),
    cache: "no-store",
  });
}

export async function createProject(
  payload: CreateProjectPayload
): Promise<ProjectDetail> {
  return backendApi.post<ProjectDetail>("/api/v1/projects", payload);
}

export async function updateProject(
  projectId: number,
  payload: UpdateProjectPayload
): Promise<ProjectDetail> {
  return backendApi.patch<ProjectDetail>(`/api/v1/projects/${projectId}`, payload);
}

export async function addBuildingFloor(
  projectId: number,
  payload: CreateBuildingFloorPayload
): Promise<BuildingFloor> {
  return backendApi.post<BuildingFloor>(
    `/api/v1/projects/${projectId}/floors`,
    payload
  );
}

export async function deleteBuildingFloor(
  projectId: number,
  floorId: number
): Promise<void> {
  return backendApi.delete<void>(`/api/v1/projects/${projectId}/floors/${floorId}`);
}

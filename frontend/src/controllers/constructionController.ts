import {
  ConstructionStageCreatePayload,
  ConstructionStageItem,
  ConstructionStageUpdatePayload,
  ProjectConstructionBoard,
  ProjectMilestone,
  SitePhoto,
  SiteProgressLog,
  SiteProgressLogCreatePayload,
} from "@/models/models";
import { backendApi } from "@/utils/api";

function serverHeaders(sessionToken?: string): HeadersInit | undefined {
  if (!sessionToken) return undefined;
  return {
    Authorization: `Bearer ${sessionToken}`,
    "X-Session-Token": sessionToken,
  };
}

export async function fetchConstructionStages(
  includeInactive = false,
  sessionToken?: string
): Promise<ConstructionStageItem[]> {
  const qs = includeInactive ? "?include_inactive=true" : "";
  return backendApi.get<ConstructionStageItem[]>(
    `/api/v1/construction/stages${qs}`,
    {
      headers: serverHeaders(sessionToken),
      cache: "no-store",
    }
  );
}

export async function createConstructionStage(
  payload: ConstructionStageCreatePayload
): Promise<ConstructionStageItem> {
  return backendApi.post<ConstructionStageItem>(
    "/api/v1/construction/stages",
    payload
  );
}

export async function updateConstructionStage(
  stageId: number,
  payload: ConstructionStageUpdatePayload
): Promise<ConstructionStageItem> {
  return backendApi.patch<ConstructionStageItem>(
    `/api/v1/construction/stages/${stageId}`,
    payload
  );
}

export async function deleteConstructionStage(stageId: number): Promise<void> {
  await backendApi.delete<void>(`/api/v1/construction/stages/${stageId}`);
}

export async function fetchProjectConstructionBoard(
  projectId: number,
  sessionToken?: string
): Promise<ProjectConstructionBoard> {
  return backendApi.get<ProjectConstructionBoard>(
    `/api/v1/construction/projects/${projectId}`,
    {
      headers: serverHeaders(sessionToken),
      cache: "no-store",
    }
  );
}

export async function logSiteProgress(
  projectId: number,
  payload: SiteProgressLogCreatePayload
): Promise<SiteProgressLog> {
  return backendApi.post<SiteProgressLog>(
    `/api/v1/construction/projects/${projectId}/logs`,
    payload
  );
}

export async function verifyProjectMilestone(
  projectId: number,
  milestoneId: number
): Promise<ProjectMilestone> {
  return backendApi.post<ProjectMilestone>(
    `/api/v1/construction/projects/${projectId}/milestones/${milestoneId}/verify`
  );
}

export async function uploadSiteLogPhoto(
  logId: number,
  file: File,
  caption?: string
): Promise<SitePhoto> {
  const formData = new FormData();
  formData.append("file", file);
  if (caption) {
    formData.append("caption", caption);
  }
  return backendApi.post<SitePhoto>(
    `/api/v1/construction/logs/${logId}/photos`,
    formData
  );
}

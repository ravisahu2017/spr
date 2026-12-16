import { ProjectSummary } from "@/models/models";

export const ACTIVE_PROJECT_COOKIE = "active_project_id";

/**
 * Resolve which project should be loaded on SSR:
 * explicit `?projectId=` query parameter takes priority, then `active_project_id`
 * cookie, falling back to the first accessible project.
 */
export function resolveActiveProject(
  projects: ProjectSummary[],
  queryProjectId?: string,
  cookieProjectId?: string
): ProjectSummary | null {
  const qId = Number(queryProjectId);
  if (Number.isInteger(qId) && qId > 0) {
    const match = projects.find((p) => p.id === qId);
    if (match) return match;
  }

  const cId = Number(cookieProjectId);
  if (Number.isInteger(cId) && cId > 0) {
    const match = projects.find((p) => p.id === cId);
    if (match) return match;
  }

  return projects[0] ?? null;
}

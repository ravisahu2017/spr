import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchProjects } from "@/controllers/projectController";
import { fetchProjectConstructionBoard } from "@/controllers/constructionController";
import { ConstructionTrackerClient } from "@/components/construction/ConstructionTrackerClient";
import {
  ACTIVE_PROJECT_COOKIE,
  resolveActiveProject,
} from "@/utils/activeProjectServer";

export const dynamic = "force-dynamic";

export default async function ConstructionPage({
  searchParams,
}: {
  searchParams: Promise<{ projectId?: string }>;
}) {
  const cookieStore = await cookies();
  const token = cookieStore.get("session_token")?.value;
  if (!token) {
    redirect("/auth");
  }

  const user = await fetchCurrentUserServer(token);
  if (!user) {
    redirect("/auth");
  }

  const projects = await fetchProjects(token);
  const { projectId } = await searchParams;
  const selectedProject = resolveActiveProject(
    projects,
    projectId,
    cookieStore.get(ACTIVE_PROJECT_COOKIE)?.value
  );

  const initialBoard = selectedProject
    ? await fetchProjectConstructionBoard(selectedProject.id, token)
    : null;

  return (
    <ConstructionTrackerClient
      projects={projects}
      initialBoard={initialBoard}
      userRole={user.role}
    />
  );
}

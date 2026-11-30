import { cookies } from "next/headers";
import { notFound, redirect } from "next/navigation";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchProjectDetail } from "@/controllers/projectController";
import { ProjectDetailClient } from "@/components/projects/ProjectDetailClient";

export const dynamic = "force-dynamic";

export default async function ProjectDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const projectId = Number(id);
  if (!Number.isInteger(projectId) || projectId <= 0) {
    notFound();
  }

  const cookieStore = await cookies();
  const token = cookieStore.get("session_token")?.value;
  if (!token) {
    redirect("/auth");
  }

  const user = await fetchCurrentUserServer(token);
  if (!user) {
    redirect("/auth");
  }

  let project;
  try {
    project = await fetchProjectDetail(projectId, token);
  } catch {
    notFound();
  }

  return <ProjectDetailClient initialProject={project} userRole={user.role} />;
}

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchProjects } from "@/controllers/projectController";
import { ProjectsManagerClient } from "@/components/projects/ProjectsManagerClient";

export const dynamic = "force-dynamic";

export default async function ProjectsPage() {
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

  return (
    <ProjectsManagerClient initialProjects={projects} userRole={user.role} />
  );
}

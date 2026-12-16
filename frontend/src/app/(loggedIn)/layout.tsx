import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { LoggedInShell } from "@/app/(loggedIn)/loggedInShell";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchProjects } from "@/controllers/projectController";
import {
  ACTIVE_PROJECT_COOKIE,
  resolveActiveProject,
} from "@/utils/activeProjectServer";

export const dynamic = "force-dynamic";

export default async function LoggedInLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const cookieStore = await cookies();
  const sessionToken = cookieStore.get("session_token")?.value;

  if (!sessionToken) {
    redirect("/auth");
  }

  const user = await fetchCurrentUserServer(sessionToken);
  if (!user) {
    redirect("/auth");
  }

  const projects = await fetchProjects(sessionToken);
  const resolvedProject = resolveActiveProject(
    projects,
    undefined,
    cookieStore.get(ACTIVE_PROJECT_COOKIE)?.value
  );

  return (
    <LoggedInShell
      user={user}
      projects={projects}
      initialActiveProjectId={resolvedProject?.id ?? 0}
    >
      {children}
    </LoggedInShell>
  );
}

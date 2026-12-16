import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { LegalDocumentsClient } from "@/components/documents/LegalDocumentsClient";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchProjectDocumentCenter } from "@/controllers/documentController";
import { fetchProjects } from "@/controllers/projectController";

export const dynamic = "force-dynamic";

export default async function DocumentsPage({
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

  if (user.role === "site_engineer") {
    return (
      <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center">
        <ShieldAlert className="mx-auto h-8 w-8 text-spr-error" />
        <h1 className="mt-3 text-lg font-semibold">Access Restricted</h1>
        <p className="mt-1 text-sm text-spr-text-secondary">
          Legal agreement templates, Bank NOCs, and buyer allotment records are
          restricted to Owner and Accounts & Sales staff.
        </p>
      </div>
    );
  }

  const projects = await fetchProjects(token);
  const { projectId } = await searchParams;
  const requestedId = Number(projectId);
  const selected =
    projects.find((p) => p.id === requestedId) ?? projects[0] ?? null;

  const initialCenter = selected
    ? await fetchProjectDocumentCenter(selected.id, token)
    : null;

  return (
    <ErrorBoundary>
      <LegalDocumentsClient
        projects={projects}
        initialCenter={initialCenter}
        userRole={user.role}
      />
    </ErrorBoundary>
  );
}

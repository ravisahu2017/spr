import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchProjects } from "@/controllers/projectController";
import { fetchPaymentPlanTemplates } from "@/controllers/salesController";
import { fetchProjectUnitMatrix } from "@/controllers/unitController";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { UnitSalesMatrixClient } from "@/components/units/UnitSalesMatrixClient";

export const dynamic = "force-dynamic";

export default async function InventorySalesPage({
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
          Unit sales pricing, token holds, and buyer inventory are restricted to
          Owner and Accounts & Sales staff.
        </p>
      </div>
    );
  }

  const [projects, paymentPlanTemplates] = await Promise.all([
    fetchProjects(token),
    fetchPaymentPlanTemplates(token),
  ]);
  const { projectId } = await searchParams;
  const requestedId = Number(projectId);
  const selected =
    projects.find((p) => p.id === requestedId) ?? projects[0] ?? null;

  const initialMatrix = selected
    ? await fetchProjectUnitMatrix(selected.id, undefined, token)
    : null;

  return (
    <ErrorBoundary>
      <UnitSalesMatrixClient
        projects={projects}
        initialMatrix={initialMatrix}
        initialTemplates={paymentPlanTemplates}
        userRole={user.role}
      />
    </ErrorBoundary>
  );
}

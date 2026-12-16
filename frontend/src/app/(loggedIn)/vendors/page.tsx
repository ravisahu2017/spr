import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchMasterOptions } from "@/controllers/masterController";
import { fetchProjects } from "@/controllers/projectController";
import {
  fetchProjectVendorBoard,
  fetchSuppliers,
} from "@/controllers/vendorController";
import { VendorsManagerClient } from "@/components/vendors/VendorsManagerClient";
import {
  ACTIVE_PROJECT_COOKIE,
  resolveActiveProject,
} from "@/utils/activeProjectServer";

export const dynamic = "force-dynamic";

export default async function VendorsPage({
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
          Material vendor pricing, 3-way matched invoices, and payables ledgers
          are restricted to Owner and Accounts & Sales staff.
        </p>
      </div>
    );
  }

  const [projects, suppliers, masterOptions] = await Promise.all([
    fetchProjects(token),
    fetchSuppliers(token),
    fetchMasterOptions({ category: "payment_mode" }, token),
  ]);

  const { projectId } = await searchParams;
  const selected = resolveActiveProject(
    projects,
    projectId,
    cookieStore.get(ACTIVE_PROJECT_COOKIE)?.value
  );

  const initialBoard = selected
    ? await fetchProjectVendorBoard(selected.id, token)
    : null;

  return (
    <VendorsManagerClient
      projects={projects}
      initialSuppliers={suppliers}
      initialBoard={initialBoard}
      masterOptions={masterOptions}
      userRole={user.role}
    />
  );
}

import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchConstructionStages } from "@/controllers/constructionController";
import { fetchMaterials } from "@/controllers/inventoryController";
import { fetchMasterOptions } from "@/controllers/masterController";
import { MastersCenterClient } from "@/components/masters/MastersCenterClient";
import { isValidMasterTab } from "@/utils/masterTabs";

export const dynamic = "force-dynamic";

export default async function MastersPage({
  searchParams,
}: {
  searchParams: Promise<{ tab?: string }>;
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

  if (user.role !== "owner") {
    return (
      <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center">
        <ShieldAlert className="mx-auto h-8 w-8 text-spr-error" />
        <h1 className="mt-3 text-lg font-semibold">Access Restricted</h1>
        <p className="mt-1 text-sm text-spr-text-secondary">
          Only the Owner / Super Admin can configure SPR Infra Homes master
          catalogs and dropdown settings.
        </p>
      </div>
    );
  }

  const [{ tab }, initialOptions, initialMaterials, initialStages] =
    await Promise.all([
      searchParams,
      fetchMasterOptions({ includeInactive: true }, token),
      fetchMaterials(token, true),
      fetchConstructionStages(true, token),
    ]);

  const initialTab = isValidMasterTab(tab) ? tab : "materials";

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">
          Settings &amp; Dropdown Lists
        </h1>
        <p className="text-sm text-spr-text-secondary">
          Manage materials, work stages, and dropdown options across the app.
        </p>
      </div>
      <MastersCenterClient
        initialOptions={initialOptions}
        initialMaterials={initialMaterials}
        initialStages={initialStages}
        initialTab={initialTab}
      />
    </div>
  );
}

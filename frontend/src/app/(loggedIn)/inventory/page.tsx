import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { fetchCurrentUserServer } from "@/controllers/authController";
import {
  fetchMaterials,
  fetchProjectInventoryBoard,
} from "@/controllers/inventoryController";
import { fetchProjectDetail, fetchProjects } from "@/controllers/projectController";
import { fetchSuppliers } from "@/controllers/vendorController";
import { InventoryManagerClient } from "@/components/inventory/InventoryManagerClient";
import {
  ACTIVE_PROJECT_COOKIE,
  resolveActiveProject,
} from "@/utils/activeProjectServer";

export const dynamic = "force-dynamic";

export default async function InventoryPage({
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

  const [projects, materials, suppliers] = await Promise.all([
    fetchProjects(token),
    fetchMaterials(token),
    user.role !== "site_engineer" ? fetchSuppliers(token) : Promise.resolve([]),
  ]);

  const { projectId } = await searchParams;
  const selected = resolveActiveProject(
    projects,
    projectId,
    cookieStore.get(ACTIVE_PROJECT_COOKIE)?.value
  );

  const [initialBoard, detail] = selected
    ? await Promise.all([
        fetchProjectInventoryBoard(selected.id, token),
        fetchProjectDetail(selected.id, token),
      ])
    : [null, null];

  return (
    <InventoryManagerClient
      projects={projects}
      materials={materials}
      suppliers={suppliers}
      initialBoard={initialBoard}
      initialFloors={detail?.floors ?? []}
      userRole={user.role}
    />
  );
}

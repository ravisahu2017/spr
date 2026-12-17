import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { fetchCurrentUserServer, fetchUsers } from "@/controllers/authController";
import { fetchProjects } from "@/controllers/projectController";
import { UsersDirectoryClient } from "@/components/users/UsersDirectoryClient";

export const dynamic = "force-dynamic";

export default async function UsersPage() {
  const cookieStore = await cookies();
  const token = cookieStore.get("session_token")?.value;
  if (!token) {
    redirect("/auth");
  }

  const user = await fetchCurrentUserServer(token);
  if (!user) {
    redirect("/auth");
  }

  if (!user.capabilities.can_manage_users) {
    return (
      <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center">
        <ShieldAlert className="mx-auto h-8 w-8 text-spr-error" />
        <h1 className="mt-3 text-lg font-semibold">Access Restricted</h1>
        <p className="mt-1 text-sm text-spr-text-secondary">
          Only the Owner / Super Admin can manage staff accounts and role
          permissions.
        </p>
      </div>
    );
  }

  const [initialUsers, projects] = await Promise.all([
    fetchUsers(token),
    fetchProjects(token),
  ]);

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold">Staff & Access Control</h1>
        <p className="text-sm text-spr-text-secondary">
          Manage SPR Infra Homes staff accounts and strict role permissions.
        </p>
      </div>
      <UsersDirectoryClient
        initialUsers={initialUsers}
        projects={projects}
        currentUserId={user.id}
      />
    </div>
  );
}

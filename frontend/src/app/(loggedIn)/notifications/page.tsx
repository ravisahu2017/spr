import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { ShieldAlert } from "lucide-react";
import { NotificationsHubClient } from "@/components/notifications/NotificationsHubClient";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchNotificationHubBoard } from "@/controllers/notificationController";
import { fetchProjects } from "@/controllers/projectController";

export const dynamic = "force-dynamic";

export default async function NotificationsPage() {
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
          The Notifications audit hub and channel rules contain buyer, vendor,
          and financial records restricted to Owner and Accounts &amp; Sales.
        </p>
      </div>
    );
  }

  const [initialBoard, projects] = await Promise.all([
    fetchNotificationHubBoard(undefined, token),
    fetchProjects(token),
  ]);

  return (
    <NotificationsHubClient
      initialBoard={initialBoard}
      projects={projects}
      userRole={user.role}
    />
  );
}

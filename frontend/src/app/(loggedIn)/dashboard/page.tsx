import Link from "next/link";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { CheckCircle2, Lock, ShieldCheck, Users } from "lucide-react";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { RoleCapabilities, UserRole } from "@/models/models";

export const dynamic = "force-dynamic";

const ROLE_TITLE: Record<UserRole, string> = {
  owner: "Owner / Super Admin",
  site_engineer: "Site Engineer",
  accounts_sales: "Accounts & Sales Team",
};

const CAPABILITY_LABELS: Array<{ key: keyof RoleCapabilities; label: string }> = [
  { key: "can_log_site_progress", label: "Daily Site Progress & Photo Logs" },
  { key: "can_manage_pos", label: "Purchase Orders Management" },
  { key: "can_verify_grn", label: "Verify Gate GRNs" },
  { key: "can_manage_unit_inventory", label: "Live Unit Inventory Grid" },
  { key: "can_view_sales_pricing", label: "Buyer Sale Prices & Cost Sheets" },
  { key: "can_manage_collections", label: "Payment Collections & Receipts" },
  { key: "can_view_profit_margins", label: "Owner Profit Margins & Dashboards" },
  { key: "can_modify_verified_site_logs", label: "Modify Verified Site Logs" },
  { key: "can_manage_users", label: "Staff Directory & RBAC Administration" },
];

export default async function DashboardPage() {
  const cookieStore = await cookies();
  const token = cookieStore.get("session_token")?.value;
  if (!token) {
    redirect("/auth");
  }
  const user = await fetchCurrentUserServer(token);
  if (!user) {
    redirect("/auth");
  }

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs font-medium uppercase tracking-wider text-spr-text-muted">
              Authenticated Session
            </p>
            <h1 className="mt-1 text-2xl font-semibold">
              Welcome, {user.full_name}
            </h1>
            <p className="mt-1 text-sm text-spr-text-secondary">
              Signed in as{" "}
              <span className="font-medium text-spr-text-primary">
                {ROLE_TITLE[user.role]}
              </span>{" "}
              ({user.phone})
            </p>
          </div>
          {user.capabilities.can_manage_users && (
            <Link
              href="/users"
              className="inline-flex items-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse transition hover:bg-spr-accent-hover"
            >
              <Users className="h-4 w-4" />
              Manage Staff & RBAC
            </Link>
          )}
        </div>
      </section>

      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <div className="mb-4 flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-spr-accent" />
          <h2 className="text-base font-semibold">
            Role Permissions & Data Boundaries
          </h2>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {CAPABILITY_LABELS.map((item) => {
            const allowed = user.capabilities[item.key];
            return (
              <div
                key={item.key}
                className="flex items-center justify-between rounded-xl border border-spr-border bg-spr-subtle px-4 py-3 text-sm"
              >
                <span className="text-spr-text-primary">{item.label}</span>
                {allowed ? (
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-spr-success">
                    <CheckCircle2 className="h-4 w-4" />
                    Allowed
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-spr-text-muted">
                    <Lock className="h-3.5 w-3.5" />
                    Restricted
                  </span>
                )}
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}

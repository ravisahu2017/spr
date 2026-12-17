import Link from "next/link";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  ClipboardList,
  FileText,
  FolderKanban,
  HardHat,
  IndianRupee,
  Lock,
  Package,
  ShieldCheck,
  Truck,
} from "lucide-react";
import { fetchCurrentUserServer } from "@/controllers/authController";
import { fetchOwnerDashboard } from "@/controllers/dashboardController";
import { OwnerDashboardClient } from "@/components/dashboard/OwnerDashboardClient";
import { RoleCapabilities, UserRole } from "@/models/models";

export const dynamic = "force-dynamic";

const ROLE_TITLE: Record<UserRole, string> = {
  owner: "Owner / Super Admin",
  project_owner: "Project Owner",
  site_engineer: "Site Engineer",
  accounts_sales: "Accounts & Sales Team",
};

const CAPABILITY_LABELS: Array<{ key: keyof RoleCapabilities; label: string }> = [
  { key: "can_log_site_progress", label: "Submit Daily Site Progress & Photos" },
  { key: "can_manage_pos", label: "Purchase Orders Management" },
  { key: "can_verify_grn", label: "Verify Gate GRNs" },
  { key: "can_manage_unit_inventory", label: "Live Unit Inventory Grid" },
  { key: "can_view_sales_pricing", label: "Buyer Sale Prices & Cost Sheets" },
  { key: "can_manage_collections", label: "Payment Collections & Receipts" },
  { key: "can_view_profit_margins", label: "Owner Profit Margins & Dashboards" },
  { key: "can_modify_verified_site_logs", label: "Modify Verified Site Logs" },
  { key: "can_manage_users", label: "Staff Directory & Role Management" },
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

  if (user.role === "owner") {
    const ownerDashboard = await fetchOwnerDashboard(token);
    return (
      <OwnerDashboardClient data={ownerDashboard} ownerName={user.full_name} />
    );
  }

  const quickActions =
    user.role === "project_owner"
      ? [
          {
            href: "/projects",
            title: "Assigned Projects",
            desc: "View floor hierarchies & progress across your assigned projects",
            icon: FolderKanban,
          },
          {
            href: "/construction",
            title: "Construction & Verify",
            desc: "Log daily progress, inspect photos & verify 100% milestones",
            icon: HardHat,
          },
          {
            href: "/inventory",
            title: "BOQ, POs & Verify GRNs",
            desc: "Approve BOQs, raise purchase orders & verify gate GRNs",
            icon: Package,
          },
          {
            href: "/contractors",
            title: "Contractors & Approvals",
            desc: "Approve contractor milestone bills & record disbursements",
            icon: ClipboardList,
          },
          {
            href: "/vendors",
            title: "Vendors & 3-Way Match",
            desc: "Approve PO-GRN vendor bills & track supplier payouts",
            icon: Truck,
          },
          {
            href: "/inventory-sales",
            title: "Unit Sales Matrix",
            desc: "Manage holds, bookings, cancellations & Cost Sheets",
            icon: Building2,
          },
          {
            href: "/collections",
            title: "Buyer Collections",
            desc: "Issue demand letters & official payment receipts",
            icon: IndianRupee,
          },
          {
            href: "/documents",
            title: "Legal Documents",
            desc: "Generate Bayana, Allotment, BBA, NOC & Possession letters",
            icon: FileText,
          },
        ]
      : user.role === "site_engineer"
      ? [
          {
            href: "/construction",
            title: "Log Daily Site Progress",
            desc: "Update floor percentages, labor counts & site photos",
            icon: HardHat,
          },
          {
            href: "/inventory",
            title: "Gate GRNs & Material Usage",
            desc: "Record gate challan receipts & daily site consumption",
            icon: Package,
          },
          {
            href: "/projects",
            title: "Assigned Projects",
            desc: "View building floor hierarchies & target timelines",
            icon: FolderKanban,
          },
        ]
      : [
          {
            href: "/inventory",
            title: "BOQ, POs & Verify GRNs",
            desc: "Manage procurement orders & inspect gate challan slips",
            icon: Package,
          },
          {
            href: "/contractors",
            title: "Contractors & Payouts",
            desc: "Draft milestone bills & record contractor disbursements",
            icon: ClipboardList,
          },
          {
            href: "/vendors",
            title: "Vendors & 3-Way Match",
            desc: "Manage suppliers, PO-GRN invoices & vendor payouts",
            icon: Truck,
          },
          {
            href: "/inventory-sales",
            title: "Unit Sales Matrix",
            desc: "Manage holds, bookings, Cost Sheets & payment plans",
            icon: Building2,
          },
          {
            href: "/collections",
            title: "Buyer Collections",
            desc: "Issue milestone demand letters & payment receipts",
            icon: IndianRupee,
          },
          {
            href: "/documents",
            title: "Legal Documents",
            desc: "Generate Bayana, Allotment, BBA, NOC & Possession docs",
            icon: FileText,
          },
        ];

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <p className="text-xs font-medium uppercase tracking-wider text-spr-text-muted">
          Staff Workspace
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
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        {quickActions.map((action) => {
          const Icon = action.icon;
          return (
            <Link
              key={action.href}
              href={action.href}
              className="flex flex-col justify-between rounded-2xl border border-spr-border bg-spr-surface p-5 transition hover:bg-spr-elevated"
            >
              <div>
                <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-spr-subtle text-spr-accent">
                  <Icon className="h-5 w-5" />
                </div>
                <h2 className="text-base font-semibold">{action.title}</h2>
                <p className="mt-1 text-xs leading-relaxed text-spr-text-secondary">
                  {action.desc}
                </p>
              </div>
              <span className="mt-4 inline-flex items-center gap-1 text-xs font-medium text-spr-text-link">
                Open <ArrowRight className="h-3.5 w-3.5" />
              </span>
            </Link>
          );
        })}
      </section>

      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <div className="mb-4 flex items-center gap-2">
          <ShieldCheck className="h-5 w-5 text-spr-accent" />
          <h2 className="text-base font-semibold">
            Your Access & Permissions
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

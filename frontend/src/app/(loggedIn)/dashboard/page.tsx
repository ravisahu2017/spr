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
  { key: "can_log_site_progress", label: "Update Daily Site Work & Photos" },
  { key: "can_manage_pos", label: "Order Site Material (PO)" },
  { key: "can_verify_grn", label: "Approve Gate Material Entries (GRN)" },
  { key: "can_manage_unit_inventory", label: "Manage Flats & Shops Board" },
  { key: "can_view_sales_pricing", label: "View Flat Prices & Price Sheets" },
  { key: "can_manage_collections", label: "Record Buyer Payments & Receipts" },
  { key: "can_view_profit_margins", label: "View Owner Profit & Summary" },
  { key: "can_modify_verified_site_logs", label: "Edit Approved Site Work Logs" },
  { key: "can_manage_users", label: "Manage Staff & Roles" },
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
            title: "My Projects",
            desc: "View floors and work progress for your assigned projects",
            icon: FolderKanban,
          },
          {
            href: "/construction",
            title: "Daily Site Work & Approval",
            desc: "Update daily work, check site photos & approve 100% stages",
            icon: HardHat,
          },
          {
            href: "/inventory",
            title: "Site Material, Orders & Gate Entry",
            desc: "Set material budgets, order material & approve gate entries",
            icon: Package,
          },
          {
            href: "/contractors",
            title: "Contractors & Bills",
            desc: "Approve contractor stage bills & record payments",
            icon: ClipboardList,
          },
          {
            href: "/vendors",
            title: "Material Suppliers & Bills",
            desc: "Approve supplier bills & record payments",
            icon: Truck,
          },
          {
            href: "/inventory-sales",
            title: "Flats & Shops",
            desc: "Manage token holds, bookings & buyer Price Sheets",
            icon: Building2,
          },
          {
            href: "/collections",
            title: "Buyer Payments",
            desc: "Send payment reminders & download payment receipts",
            icon: IndianRupee,
          },
          {
            href: "/documents",
            title: "Legal Documents",
            desc: "Download Bayana, Allotment, BBA, Bank NOC & Handover letters",
            icon: FileText,
          },
        ]
      : user.role === "site_engineer"
      ? [
          {
            href: "/construction",
            title: "Update Daily Site Work",
            desc: "Enter floor work %, worker count & site photos",
            icon: HardHat,
          },
          {
            href: "/inventory",
            title: "Gate Material & Daily Usage",
            desc: "Log truck deliveries with slip photo & daily material used",
            icon: Package,
          },
          {
            href: "/projects",
            title: "Assigned Projects",
            desc: "View building floors & project dates",
            icon: FolderKanban,
          },
        ]
      : [
          {
            href: "/inventory",
            title: "Site Material & Gate Entry",
            desc: "Order material, set budget & check gate delivery slips",
            icon: Package,
          },
          {
            href: "/contractors",
            title: "Contractors & Bills",
            desc: "Add contractor bills & record payments",
            icon: ClipboardList,
          },
          {
            href: "/vendors",
            title: "Material Suppliers & Bills",
            desc: "Add suppliers, check order bills & record payments",
            icon: Truck,
          },
          {
            href: "/inventory-sales",
            title: "Flats & Shops",
            desc: "Manage holds, bookings, Price Sheets & payment plans",
            icon: Building2,
          },
          {
            href: "/collections",
            title: "Buyer Payments",
            desc: "Send payment reminders & download buyer receipts",
            icon: IndianRupee,
          },
          {
            href: "/documents",
            title: "Legal Documents",
            desc: "Create Bayana, Allotment, BBA, Bank NOC & Handover letters",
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

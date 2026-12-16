"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Building2,
  ClipboardList,
  FileText,
  FolderKanban,
  HardHat,
  HelpCircle,
  IndianRupee,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  Truck,
  Users,
  X,
} from "lucide-react";
import { ThemeProvider } from "@/theme/ThemeProvider";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { StaffUser, UserRole } from "@/models/models";
import { logoutStaff } from "@/controllers/authController";

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  roles: UserRole[];
  comingSoon?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  {
    label: "Overview",
    href: "/dashboard",
    icon: LayoutDashboard,
    roles: ["owner", "site_engineer", "accounts_sales"],
  },
  {
    label: "Projects",
    href: "/projects",
    icon: FolderKanban,
    roles: ["owner", "site_engineer", "accounts_sales"],
  },
  {
    label: "Construction Logs",
    href: "/construction",
    icon: HardHat,
    roles: ["owner", "site_engineer", "accounts_sales"],
  },
  {
    label: "Material & GRN",
    href: "/inventory",
    icon: Package,
    roles: ["owner", "site_engineer", "accounts_sales"],
  },
  {
    label: "Contractors",
    href: "/contractors",
    icon: ClipboardList,
    roles: ["owner", "accounts_sales"],
  },
  {
    label: "Vendors",
    href: "/vendors",
    icon: Truck,
    roles: ["owner", "accounts_sales"],
  },
  {
    label: "Unit Sales Matrix",
    href: "/inventory-sales",
    icon: Building2,
    roles: ["owner", "accounts_sales"],
  },
  {
    label: "Buyer Collections",
    href: "/collections",
    icon: IndianRupee,
    roles: ["owner", "accounts_sales"],
  },
  {
    label: "Legal Documents",
    href: "/documents",
    icon: FileText,
    roles: ["owner", "accounts_sales"],
  },
  {
    label: "Staff & Roles",
    href: "/users",
    icon: Users,
    roles: ["owner"],
  },
  {
    label: "Help & FAQ",
    href: "/faq",
    icon: HelpCircle,
    roles: ["owner", "site_engineer", "accounts_sales"],
  },
];

const ROLE_LABELS: Record<UserRole, string> = {
  owner: "Owner / Super Admin",
  site_engineer: "Site Engineer",
  accounts_sales: "Accounts & Sales",
};

export function LoggedInShell({
  user,
  children,
}: {
  user: StaffUser;
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const visibleNav = NAV_ITEMS.filter((item) => item.roles.includes(user.role));

  const handleLogout = async () => {
    await logoutStaff();
    if (typeof window !== "undefined") {
      window.localStorage.removeItem("session_token");
      window.localStorage.removeItem("user_name");
    }
    router.push("/auth");
    router.refresh();
  };

  const renderNavLinks = (onNavigate?: () => void) => (
    <nav className="space-y-1">
      {visibleNav.map((item) => {
        const Icon = item.icon;
        const active =
          pathname === item.href ||
          (item.href !== "/dashboard" && pathname.startsWith(`${item.href}/`));
        if (item.comingSoon) {
          return (
            <div
              key={item.href}
              className="flex items-center justify-between rounded-xl px-3 py-2 text-sm text-spr-text-muted"
            >
              <span className="flex items-center gap-2.5">
                <Icon className="h-4 w-4" />
                {item.label}
              </span>
              <span className="rounded bg-spr-subtle px-1.5 py-0.5 text-[10px] font-medium">
                Soon
              </span>
            </div>
          );
        }
        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onNavigate}
            className={`flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition ${
              active
                ? "bg-spr-inverse text-spr-text-inverse"
                : "text-spr-text-secondary hover:bg-spr-subtle hover:text-spr-text-primary"
            }`}
          >
            <Icon className="h-4 w-4" />
            {item.label}
          </Link>
        );
      })}
    </nav>
  );

  return (
    <ThemeProvider theme="spr-employees">
      <div className="min-h-screen bg-spr-page text-spr-text-primary lg:flex">
        {/* Desktop Sidebar */}
        <aside className="hidden w-64 shrink-0 flex-col justify-between border-r border-spr-border bg-spr-surface p-4 lg:sticky lg:top-0 lg:flex lg:h-screen lg:overflow-y-auto">
          <div className="space-y-6">
            <Link href="/dashboard" className="flex items-center gap-2.5 px-2">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-spr-inverse text-spr-text-inverse">
                <Building2 className="h-4 w-4 text-spr-accent" />
              </div>
              <div>
                <p className="text-sm font-semibold">SPR Infra Homes</p>
                <p className="text-[11px] text-spr-text-muted">ERP Workspace</p>
              </div>
            </Link>
            {renderNavLinks()}
          </div>

          <div className="space-y-3 border-t border-spr-border pt-4">
            <div className="rounded-xl bg-spr-subtle p-3">
              <p className="truncate text-xs font-semibold text-spr-text-primary">
                {user.full_name}
              </p>
              <p className="text-[11px] text-spr-text-muted">
                {ROLE_LABELS[user.role]}
              </p>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs font-medium text-spr-text-secondary transition hover:bg-spr-subtle"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign Out
            </button>
          </div>
        </aside>

        {/* Mobile Header & Drawer */}
        <div className="flex flex-1 flex-col">
          <header className="flex items-center justify-between border-b border-spr-border bg-spr-surface px-4 py-3 lg:hidden">
            <Link href="/dashboard" className="flex items-center gap-2">
              <Building2 className="h-5 w-5 text-spr-accent" />
              <span className="text-sm font-semibold">SPR Infra Homes</span>
            </Link>
            <div className="flex items-center gap-2">
              <span className="rounded-full bg-spr-subtle px-2.5 py-1 text-[11px] font-medium text-spr-text-secondary">
                {ROLE_LABELS[user.role]}
              </span>
              <button
                type="button"
                aria-label="Toggle navigation"
                onClick={() => setMobileMenuOpen((prev) => !prev)}
                className="rounded-lg border border-spr-border bg-spr-subtle p-2 text-spr-text-primary"
              >
                {mobileMenuOpen ? (
                  <X className="h-4 w-4" />
                ) : (
                  <Menu className="h-4 w-4" />
                )}
              </button>
            </div>
          </header>

          {mobileMenuOpen && (
            <div className="border-b border-spr-border bg-spr-surface p-4 lg:hidden">
              {renderNavLinks(() => setMobileMenuOpen(false))}
              <button
                type="button"
                onClick={handleLogout}
                className="mt-4 inline-flex w-full items-center justify-center gap-2 rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs font-medium text-spr-text-primary"
              >
                <LogOut className="h-3.5 w-3.5" />
                Sign Out ({user.full_name})
              </button>
            </div>
          )}

          <main className="mx-auto w-full max-w-[var(--theme-content-width)] flex-1 px-4 py-6 sm:px-6">
            <ErrorBoundary>{children}</ErrorBoundary>
          </main>
        </div>
      </div>
    </ThemeProvider>
  );
}

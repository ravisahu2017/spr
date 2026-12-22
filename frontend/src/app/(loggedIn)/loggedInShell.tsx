"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Bell,
  Building2,
  ClipboardCheck,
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
  SlidersHorizontal,
  Truck,
  Users,
  X,
} from "lucide-react";
import { ThemeProvider } from "@/theme/ThemeProvider";
import { ErrorBoundary } from "@/components/ErrorBoundary";
import { ProjectSelector } from "@/components/projects/ProjectSelector";
import {
  ActiveProjectProvider,
  useActiveProject,
} from "@/context/ActiveProjectContext";
import { ProjectSummary, StaffUser, UserRole } from "@/models/models";
import { logoutStaff } from "@/controllers/authController";

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  roles: UserRole[];
}

const PORTFOLIO_NAV_ITEMS: NavItem[] = [
  {
    label: "Home",
    href: "/dashboard",
    icon: LayoutDashboard,
    roles: ["owner", "project_owner", "site_engineer", "accounts_sales"],
  },
  {
    label: "Projects",
    href: "/projects",
    icon: FolderKanban,
    roles: ["owner", "project_owner", "site_engineer", "accounts_sales"],
  },
  {
    label: "Payment Approvals",
    href: "/approvals",
    icon: ClipboardCheck,
    roles: ["owner", "project_owner"],
  },
];

const PROJECT_CONSTRUCTION_NAV_ITEMS: NavItem[] = [
  {
    label: "Daily Site Work",
    href: "/construction",
    icon: HardHat,
    roles: ["owner", "project_owner", "site_engineer", "accounts_sales"],
  },
  {
    label: "Site Material & Stock",
    href: "/inventory",
    icon: Package,
    roles: ["owner", "project_owner", "site_engineer", "accounts_sales"],
  },
  {
    label: "Contractors",
    href: "/contractors",
    icon: ClipboardList,
    roles: ["owner", "project_owner", "accounts_sales"],
  },
  {
    label: "Material Suppliers",
    href: "/vendors",
    icon: Truck,
    roles: ["owner", "project_owner", "accounts_sales"],
  },
];

const PROJECT_SALES_NAV_ITEMS: NavItem[] = [
  {
    label: "Flats & Shops",
    href: "/inventory-sales",
    icon: Building2,
    roles: ["owner", "project_owner", "accounts_sales"],
  },
  {
    label: "Buyer Payments",
    href: "/collections",
    icon: IndianRupee,
    roles: ["owner", "project_owner", "accounts_sales"],
  },
  {
    label: "Legal Documents",
    href: "/documents",
    icon: FileText,
    roles: ["owner", "project_owner", "accounts_sales"],
  },
];

const UTILITY_NAV_ITEMS: NavItem[] = [
  {
    label: "WhatsApp & SMS",
    href: "/notifications",
    icon: Bell,
    roles: ["owner", "project_owner", "accounts_sales"],
  },
  {
    label: "Settings & Lists",
    href: "/masters",
    icon: SlidersHorizontal,
    roles: ["owner"],
  },
  {
    label: "Staff & Roles",
    href: "/users",
    icon: Users,
    roles: ["owner"],
  },
  {
    label: "Help & Guide",
    href: "/faq",
    icon: HelpCircle,
    roles: ["owner", "project_owner", "site_engineer", "accounts_sales"],
  },
];

const ROLE_LABELS: Record<UserRole, string> = {
  owner: "Owner / Super Admin",
  project_owner: "Project Owner",
  site_engineer: "Site Engineer",
  accounts_sales: "Accounts & Sales",
};

export function LoggedInShell({
  user,
  projects,
  initialActiveProjectId,
  children,
}: {
  user: StaffUser;
  projects: ProjectSummary[];
  initialActiveProjectId: number;
  children: React.ReactNode;
}) {
  return (
    <ActiveProjectProvider
      initialProjects={projects}
      initialActiveProjectId={initialActiveProjectId}
    >
      <LoggedInShellInner user={user}>{children}</LoggedInShellInner>
    </ActiveProjectProvider>
  );
}

function LoggedInShellInner({
  user,
  children,
}: {
  user: StaffUser;
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const {
    projects: activeProjects,
    activeProject,
    activeProjectId,
    setActiveProjectId,
  } = useActiveProject();

  const visiblePortfolioNav = PORTFOLIO_NAV_ITEMS.filter((item) =>
    item.roles.includes(user.role)
  );
  const visibleConstructionNav = PROJECT_CONSTRUCTION_NAV_ITEMS.filter((item) =>
    item.roles.includes(user.role)
  );
  const visibleSalesNav = PROJECT_SALES_NAV_ITEMS.filter((item) =>
    item.roles.includes(user.role)
  );
  const visibleUtilityNav = UTILITY_NAV_ITEMS.filter((item) =>
    item.roles.includes(user.role)
  );

  const isActiveHref = (href: string) =>
    pathname === href ||
    (href !== "/dashboard" && pathname.startsWith(`${href}/`));

  const handleLogout = async () => {
    await logoutStaff();
    if (typeof window !== "undefined") {
      window.localStorage.removeItem("session_token");
      window.localStorage.removeItem("user_name");
    }
    router.push("/auth");
    router.refresh();
  };

  const renderNavItem = (
    item: NavItem,
    onNavigate?: () => void,
    compact = false
  ) => {
    const Icon = item.icon;
    const active = isActiveHref(item.href);
    return (
      <Link
        key={item.href}
        href={item.href}
        onClick={onNavigate}
        className={`flex items-center gap-2.5 rounded-xl px-2.5 font-medium transition ${
          compact ? "py-1.5 text-[13px]" : "py-2 text-sm"
        } ${
          active
            ? "bg-spr-accent font-semibold text-spr-text-inverse shadow-sm"
            : "text-spr-sidebar-muted hover:bg-spr-sidebar-surface hover:text-spr-sidebar-text"
        }`}
      >
        <Icon className="h-4 w-4 shrink-0" />
        <span className="truncate">{item.label}</span>
      </Link>
    );
  };

  const renderPrimaryNavigation = (
    onNavigate?: () => void,
    includeProjectPicker = true
  ) => (
    <div className="space-y-3">
      <nav className="space-y-1">
        {visiblePortfolioNav.map((item) => renderNavItem(item, onNavigate))}
      </nav>

      {/* Project-Scoped Workspace Container */}
      <div className="space-y-2 rounded-2xl border border-spr-sidebar-border bg-spr-sidebar-surface/90 p-2.5">
        {activeProjects.length > 0 && includeProjectPicker && (
          <div className="space-y-1">
            <span className="block px-1 text-[10px] font-semibold uppercase tracking-wider text-spr-sidebar-muted">
              Active Project
            </span>
            <ProjectSelector
              projects={activeProjects}
              selectedProjectId={activeProjectId}
              onSelect={setActiveProjectId}
              align="left"
              compact
              tone="sidebar"
            />
          </div>
        )}
        {activeProject && !includeProjectPicker && (
          <p className="truncate px-1 text-[10px] font-semibold uppercase tracking-wider text-spr-sidebar-muted">
            Project · {activeProject.code}
          </p>
        )}

        <nav className="space-y-2 pt-0.5">
          {visibleConstructionNav.length > 0 && (
            <div className="space-y-0.5">
              {visibleSalesNav.length > 0 && (
                <span className="block px-2 pb-0.5 text-[10px] font-semibold uppercase tracking-wider text-spr-sidebar-muted">
                  Construction
                </span>
              )}
              {visibleConstructionNav.map((item) =>
                renderNavItem(item, onNavigate, true)
              )}
            </div>
          )}

          {visibleSalesNav.length > 0 && (
            <div className="space-y-0.5 border-t border-spr-sidebar-border pt-2">
              <span className="block px-2 pb-0.5 text-[10px] font-semibold uppercase tracking-wider text-spr-sidebar-muted">
                Sales &amp; Legal
              </span>
              {visibleSalesNav.map((item) =>
                renderNavItem(item, onNavigate, true)
              )}
            </div>
          )}
        </nav>
      </div>
    </div>
  );

  const renderBottomUtilityNav = (onNavigate?: () => void) => (
    <nav className="space-y-1">
      {visibleUtilityNav.map((item) => renderNavItem(item, onNavigate, true))}
    </nav>
  );

  return (
    <ThemeProvider theme="spr-employees">
      <div className="min-h-screen bg-spr-page text-spr-text-primary lg:flex">
        {/* Desktop Sidebar */}
        <aside className="hidden w-64 shrink-0 flex-col justify-between border-r border-spr-sidebar-border bg-spr-sidebar p-3.5 text-spr-sidebar-text lg:sticky lg:top-0 lg:flex lg:h-screen lg:overflow-y-auto">
          <div className="space-y-4">
            <Link href="/dashboard" className="flex items-center gap-2.5 px-1.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-spr-accent text-spr-text-inverse shadow-sm">
                <Building2 className="h-4 w-4 text-spr-text-inverse" />
              </div>
              <div>
                <p className="text-sm font-bold tracking-tight text-spr-sidebar-text">
                  SPR Infra Homes
                </p>
                <p className="text-[11px] text-spr-sidebar-muted">ERP Workspace</p>
              </div>
            </Link>
            {renderPrimaryNavigation()}
          </div>

          <div className="mt-4 space-y-2.5 border-t border-spr-sidebar-border pt-3">
            {renderBottomUtilityNav()}
            <div className="rounded-xl border border-spr-sidebar-border bg-spr-sidebar-surface p-2.5">
              <p className="truncate text-xs font-semibold text-spr-sidebar-text">
                {user.full_name}
              </p>
              <p className="text-[11px] text-spr-sidebar-muted">
                {ROLE_LABELS[user.role]}
              </p>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-spr-sidebar-border bg-spr-sidebar-surface px-3 py-2 text-xs font-medium text-spr-sidebar-text transition hover:bg-spr-accent hover:border-spr-accent"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign Out
            </button>
          </div>
        </aside>

        {/* Mobile Header & Drawer */}
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="flex items-center justify-between gap-2 border-b border-spr-sidebar-border bg-spr-sidebar px-3 py-2.5 text-spr-sidebar-text lg:hidden">
            {activeProjects.length > 0 ? (
              <div className="min-w-0 flex-1 sm:max-w-xs">
                <ProjectSelector
                  projects={activeProjects}
                  selectedProjectId={activeProjectId}
                  onSelect={setActiveProjectId}
                  align="left"
                  compact
                  tone="sidebar"
                />
              </div>
            ) : (
              <Link href="/dashboard" className="flex items-center gap-2">
                <Building2 className="h-5 w-5 text-spr-accent" />
                <span className="text-sm font-semibold text-spr-sidebar-text">
                  SPR Infra Homes
                </span>
              </Link>
            )}
            <div className="flex shrink-0 items-center gap-2">
              <span className="hidden rounded-full border border-spr-sidebar-border bg-spr-sidebar-surface px-2.5 py-1 text-[11px] font-medium text-spr-sidebar-text sm:inline-flex">
                {ROLE_LABELS[user.role]}
              </span>
              <button
                type="button"
                aria-label="Toggle navigation"
                onClick={() => setMobileMenuOpen((prev) => !prev)}
                className="rounded-lg border border-spr-sidebar-border bg-spr-sidebar-surface p-2 text-spr-sidebar-text"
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
            <div className="space-y-3 border-b border-spr-sidebar-border bg-spr-sidebar p-4 text-spr-sidebar-text lg:hidden">
              {renderPrimaryNavigation(() => setMobileMenuOpen(false), false)}
              <div className="space-y-2.5 border-t border-spr-sidebar-border pt-3">
                {renderBottomUtilityNav(() => setMobileMenuOpen(false))}
                <div className="rounded-xl border border-spr-sidebar-border bg-spr-sidebar-surface px-3 py-2">
                  <p className="truncate text-xs font-semibold text-spr-sidebar-text">
                    {user.full_name}
                  </p>
                  <p className="text-[11px] text-spr-sidebar-muted">
                    {ROLE_LABELS[user.role]}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-spr-sidebar-border bg-spr-sidebar-surface px-3 py-2 text-xs font-medium text-spr-sidebar-text transition hover:bg-spr-accent hover:border-spr-accent"
              >
                <LogOut className="h-3.5 w-3.5" />
                Sign Out ({user.full_name})
              </button>
            </div>
          )}

          <main className="mx-auto w-full min-w-0 max-w-[var(--theme-content-width)] flex-1 px-4 py-6 sm:px-6">
            <ErrorBoundary>{children}</ErrorBoundary>
          </main>
        </div>
      </div>
    </ThemeProvider>
  );
}

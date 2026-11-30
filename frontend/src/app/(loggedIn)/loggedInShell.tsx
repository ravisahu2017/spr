"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { Building2, LogOut } from "lucide-react";
import { ThemeProvider } from "@/theme/ThemeProvider";
import { ErrorBoundary } from "@/components/ErrorBoundary";

export function LoggedInShell({ children }: { children: React.ReactNode }) {
  const router = useRouter();

  const handleLogout = () => {
    if (typeof window !== "undefined") {
      window.localStorage.removeItem("session_token");
      window.localStorage.removeItem("user_name");
    }
    router.push("/auth");
  };

  return (
    <ThemeProvider theme="spr-employees">
      <div className="min-h-screen bg-spr-page text-spr-text-primary">
        <header className="border-b border-spr-border bg-spr-surface">
          <div className="mx-auto flex max-w-[var(--theme-content-width)] items-center justify-between px-4 py-3 sm:px-6">
            <Link href="/dashboard" className="flex items-center gap-2.5">
              <Building2 className="h-5 w-5 text-spr-accent" />
              <span className="text-sm font-semibold">
                SPR Infra Homes ERP
              </span>
            </Link>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-lg border border-spr-border bg-spr-subtle px-3 py-1.5 text-xs font-medium text-spr-text-secondary hover:bg-spr-elevated"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign Out
            </button>
          </div>
        </header>
        <main className="mx-auto max-w-[var(--theme-content-width)] px-4 py-6 sm:px-6">
          <ErrorBoundary>{children}</ErrorBoundary>
        </main>
      </div>
    </ThemeProvider>
  );
}

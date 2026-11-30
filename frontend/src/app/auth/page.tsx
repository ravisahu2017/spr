import Link from "next/link";
import { ArrowLeft, Building2, Lock } from "lucide-react";
import { ThemeProvider } from "@/theme/ThemeProvider";

export default function AuthPage() {
  return (
    <ThemeProvider theme="spr-employees">
      <div className="flex min-h-screen items-center justify-center bg-spr-page px-4 py-12 text-spr-text-primary">
        <div className="w-full max-w-md rounded-2xl border border-spr-border bg-spr-surface p-8 shadow-[var(--theme-shadow-medium)]">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-spr-inverse text-spr-text-inverse">
              <Building2 className="h-5 w-5 text-spr-accent" />
            </div>
            <div>
              <h1 className="text-lg font-semibold">SPR Staff Sign-In</h1>
              <p className="text-xs text-spr-text-muted">
                Owner · Site Engineer · Accounts & Sales
              </p>
            </div>
          </div>

          <div className="mt-6 rounded-xl border border-spr-border bg-spr-subtle p-4 text-sm text-spr-text-secondary">
            <div className="flex items-start gap-2.5">
              <Lock className="mt-0.5 h-4 w-4 shrink-0 text-spr-accent" />
              <p>
                Role-based authentication and user directory will be activated in
                task <span className="font-mono font-medium">[T1.2]</span>.
              </p>
            </div>
          </div>

          <div className="mt-6 flex justify-between text-sm">
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 text-spr-text-link hover:underline"
            >
              <ArrowLeft className="h-4 w-4" />
              Back to Home
            </Link>
          </div>
        </div>
      </div>
    </ThemeProvider>
  );
}

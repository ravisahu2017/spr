import Link from "next/link";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { ArrowLeft, Building2 } from "lucide-react";
import { ThemeProvider } from "@/theme/ThemeProvider";
import { LoginForm } from "@/components/auth/LoginForm";
import { fetchCurrentUserServer } from "@/controllers/authController";

export const dynamic = "force-dynamic";

export default async function AuthPage() {
  const cookieStore = await cookies();
  const token = cookieStore.get("session_token")?.value;
  if (token) {
    const existingUser = await fetchCurrentUserServer(token);
    if (existingUser) {
      redirect("/dashboard");
    }
  }

  const isDev = process.env.NODE_ENV !== "production";

  return (
    <ThemeProvider theme="spr-employees">
      <div className="flex min-h-screen items-center justify-center bg-spr-page px-4 py-12 text-spr-text-primary">
        <div className="w-full max-w-md rounded-2xl border border-spr-border bg-spr-surface p-8 shadow-[var(--theme-shadow-medium)]">
          <div className="mb-6 flex items-center gap-3">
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

          <LoginForm showDevQuickFill={isDev} />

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

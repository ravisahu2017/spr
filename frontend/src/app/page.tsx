import Link from "next/link";
import {
  ArrowRight,
  Building2,
  ClipboardCheck,
  FileText,
  HardHat,
  Layers,
  PackageCheck,
  ShieldCheck,
} from "lucide-react";
import { ThemeProvider } from "@/theme/ThemeProvider";
import { fetchBackendHealth } from "@/controllers/healthController";

export const dynamic = "force-dynamic";

const CAPABILITIES = [
  {
    icon: HardHat,
    title: "Floor-Wise Construction Control",
    description:
      "Track project-level and repeating floor-wise milestones with timestamped site photos and daily labor headcounts.",
  },
  {
    icon: PackageCheck,
    title: "Anti-Pilferage Stock Ledger",
    description:
      "Enforce PO -> Gate Photo GRN -> Daily Consumption with BOQ budgets and instant low-stock or overrun alerts.",
  },
  {
    icon: Building2,
    title: "Live Unit Inventory Matrix",
    description:
      "Real-time floor-by-floor availability grid across 1–5 BHK flats and commercial shops, eliminating double-bookings.",
  },
  {
    icon: FileText,
    title: "Automated Demand & Legal Docs",
    description:
      "Trigger buyer demand letters on slab completion and generate Bayana Patra, Allotment, BBA, NOC, and Possession docs.",
  },
];

export default async function HomePage() {
  const health = await fetchBackendHealth();

  return (
    <ThemeProvider theme="spr-website">
      <div className="min-h-screen bg-spr-page text-spr-text-primary">
        <header className="border-b border-spr-border bg-spr-surface/90 backdrop-blur">
          <div className="mx-auto flex max-w-[var(--theme-content-width)] items-center justify-between px-6 py-4">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-spr-inverse text-spr-text-inverse">
                <Layers className="h-5 w-5 text-spr-accent" />
              </div>
              <div>
                <p className="text-base font-semibold tracking-tight">
                  SPR Infra Homes
                </p>
                <p className="text-xs text-spr-text-muted">
                  Ghaziabad · Operations & Sales ERP
                </p>
              </div>
            </div>

            <div className="flex items-center gap-4">
              <span className="hidden items-center gap-2 rounded-full border border-spr-border bg-spr-subtle px-3 py-1 text-xs font-medium text-spr-text-secondary sm:inline-flex">
                <span
                  className={`h-2 w-2 rounded-full ${
                    health?.status === "ok" ? "bg-spr-success" : "bg-spr-warning"
                  }`}
                />
                API {health?.status === "ok" ? "Connected" : "Standby"}
              </span>
              <Link
                href="/auth"
                className="inline-flex items-center gap-2 rounded-lg bg-spr-accent px-4 py-2 text-sm font-medium text-spr-text-inverse transition hover:bg-spr-accent-hover"
              >
                Staff Portal
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-[var(--theme-content-width)] px-6 py-14">
          <section className="grid gap-10 lg:grid-cols-12 lg:items-center">
            <div className="space-y-6 lg:col-span-7">
              <div className="inline-flex items-center gap-2 rounded-full border border-spr-border bg-spr-surface px-3.5 py-1.5 text-xs font-medium text-spr-text-secondary">
                <ShieldCheck className="h-4 w-4 text-spr-accent" />
                Sprint 1 Foundation · Construction & Procurement Control
              </div>
              <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
                Every bag of cement tracked. Every floor milestone connected to
                sales.
              </h1>
              <p className="max-w-2xl text-base leading-relaxed text-spr-text-secondary sm:text-lg">
                Unified real estate ERP engineered for SPR Infra Homes across
                multi-story residential apartments (1–5 BHK) and commercial
                shops in Ghaziabad.
              </p>
              <div className="flex flex-wrap items-center gap-3">
                <Link
                  href="/auth"
                  className="inline-flex items-center gap-2 rounded-xl bg-spr-inverse px-5 py-3 text-sm font-medium text-spr-text-inverse transition hover:opacity-90"
                >
                  Open Operations Portal
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <a
                  href="http://localhost:8000/docs"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-xl border border-spr-border bg-spr-surface px-5 py-3 text-sm font-medium text-spr-text-primary transition hover:bg-spr-subtle"
                >
                  <ClipboardCheck className="h-4 w-4 text-spr-accent" />
                  Backend API Docs
                </a>
              </div>
            </div>

            <div className="rounded-2xl border border-spr-border bg-spr-surface p-6 shadow-[var(--theme-shadow-medium)] lg:col-span-5">
              <p className="text-xs font-semibold uppercase tracking-wider text-spr-text-muted">
                Platform Architecture Status
              </p>
              <div className="mt-4 space-y-3">
                <div className="flex items-center justify-between rounded-xl bg-spr-subtle px-4 py-3 text-sm">
                  <span className="text-spr-text-secondary">Backend API</span>
                  <span className="font-mono text-xs font-semibold text-spr-text-primary">
                    {health ? health.status.toUpperCase() : "OFFLINE"}
                  </span>
                </div>
                <div className="flex items-center justify-between rounded-xl bg-spr-subtle px-4 py-3 text-sm">
                  <span className="text-spr-text-secondary">PostgreSQL</span>
                  <span className="font-mono text-xs font-semibold text-spr-text-primary">
                    {health ? health.database.toUpperCase() : "PENDING"}
                  </span>
                </div>
                <div className="flex items-center justify-between rounded-xl bg-spr-subtle px-4 py-3 text-sm">
                  <span className="text-spr-text-secondary">Media Storage</span>
                  <span className="font-mono text-xs font-semibold text-spr-text-primary">
                    {health?.storage_ready ? "DOCKER VOLUME READY" : "STANDBY"}
                  </span>
                </div>
              </div>
            </div>
          </section>

          <section className="mt-16 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {CAPABILITIES.map((item) => {
              const Icon = item.icon;
              return (
                <article
                  key={item.title}
                  className="rounded-2xl border border-spr-border bg-spr-surface p-6 transition hover:bg-spr-elevated"
                >
                  <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-spr-subtle text-spr-accent">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h2 className="text-base font-semibold">{item.title}</h2>
                  <p className="mt-2 text-sm leading-relaxed text-spr-text-secondary">
                    {item.description}
                  </p>
                </article>
              );
            })}
          </section>
        </main>
      </div>
    </ThemeProvider>
  );
}

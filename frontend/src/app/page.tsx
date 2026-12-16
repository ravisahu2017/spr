import type { Metadata } from "next";
import Link from "next/link";
import {
  Building2,
  Clock,
  Home,
  Lock,
  MapPin,
  ShieldCheck,
  Store,
} from "lucide-react";
import { ThemeProvider } from "@/theme/ThemeProvider";

export const metadata: Metadata = {
  title: "SPR Infra Homes — Ghaziabad | Coming Soon",
  description:
    "SPR Infra Homes develops 1–5 BHK residential apartments and ground-floor commercial shops in Ghaziabad, Uttar Pradesh. Our new public showcase is coming soon.",
};

const OFFERINGS = [
  {
    icon: Home,
    title: "1–5 BHK Residences",
    description:
      "Well-proportioned multi-story family homes crafted for natural light, practical layouts, and lasting build quality.",
  },
  {
    icon: Store,
    title: "Commercial Shops",
    description:
      "Accessible ground-floor retail spaces positioned within growing residential communities for everyday convenience.",
  },
  {
    icon: ShieldCheck,
    title: "Ghaziabad Craftsmanship",
    description:
      "Multi-project residential and commercial developments across Ghaziabad with disciplined engineering and transparent delivery.",
  },
];

const UPCOMING_HIGHLIGHTS = [
  "Project portfolio across Ghaziabad residential corridors",
  "Floor-by-floor 1–5 BHK apartment & retail configurations",
  "Direct buyer enquiries and site-visit scheduling",
];

export default function HomePage() {
  return (
    <ThemeProvider theme="spr-website">
      <div className="flex min-h-screen flex-col bg-spr-page text-spr-text-primary">
        <header className="border-b border-spr-border bg-spr-surface/90 backdrop-blur">
          <div className="mx-auto flex max-w-[var(--theme-content-width)] items-center justify-between px-6 py-4">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-spr-inverse text-spr-text-inverse">
                <Building2 className="h-5 w-5 text-spr-accent" />
              </div>
              <div>
                <p className="text-base font-semibold tracking-tight">
                  SPR Infra Homes
                </p>
                <p className="flex items-center gap-1 text-xs text-spr-text-muted">
                  <MapPin className="h-3 w-3 text-spr-accent" />
                  Ghaziabad, Uttar Pradesh
                </p>
              </div>
            </div>

            <Link
              href="/auth"
              className="inline-flex items-center gap-1.5 rounded-lg border border-spr-border bg-spr-subtle px-3 py-1.5 text-xs font-medium text-spr-text-secondary transition hover:border-spr-accent hover:text-spr-text-primary"
            >
              <Lock className="h-3.5 w-3.5 text-spr-accent" />
              Staff Portal
            </Link>
          </div>
        </header>

        <main className="mx-auto flex w-full max-w-[var(--theme-content-width)] flex-1 flex-col justify-center px-6 py-14 sm:py-20">
          <section className="grid gap-10 lg:grid-cols-12 lg:items-center">
            <div className="space-y-6 lg:col-span-7">
              <div className="inline-flex items-center gap-2 rounded-full border border-spr-border bg-spr-surface px-3.5 py-1.5 text-xs font-medium text-spr-text-secondary">
                <Clock className="h-3.5 w-3.5 text-spr-accent" />
                Public Showcase · Coming Soon
              </div>

              <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
                Quality homes and commercial spaces across Ghaziabad.
              </h1>

              <p className="max-w-2xl text-base leading-relaxed text-spr-text-secondary sm:text-lg">
                SPR Infra Homes develops multi-story residential apartments
                (1, 2, 3, 4 &amp; 5 BHK) and ground-floor commercial shops in
                Ghaziabad, Uttar Pradesh. Our public website and project
                showcase are currently under preparation and launching shortly.
              </p>

              <div className="flex flex-wrap items-center gap-3 text-xs text-spr-text-muted">
                <span className="rounded-full border border-spr-border bg-spr-surface px-3 py-1.5 font-medium text-spr-text-secondary">
                  1–5 BHK Residential Flats
                </span>
                <span className="rounded-full border border-spr-border bg-spr-surface px-3 py-1.5 font-medium text-spr-text-secondary">
                  Ground-Floor Commercial Shops
                </span>
                <span className="rounded-full border border-spr-border bg-spr-surface px-3 py-1.5 font-medium text-spr-text-secondary">
                  Ghaziabad, UP
                </span>
              </div>
            </div>

            <div className="rounded-2xl border border-spr-border bg-spr-inverse p-7 text-spr-text-inverse shadow-[var(--theme-shadow-medium)] lg:col-span-5">
              <p className="text-xs font-semibold uppercase tracking-wider text-spr-accent">
                Coming Soon
              </p>
              <h2 className="mt-2 text-2xl font-semibold tracking-tight">
                Our Online Experience Is Launching Soon
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-spr-text-inverse/80">
                We are putting the finishing touches on our digital home for
                homebuyers, investors, and retail partners.
              </p>

              <ul className="mt-6 space-y-3 border-t border-spr-text-inverse/15 pt-5 text-sm text-spr-text-inverse/90">
                {UPCOMING_HIGHLIGHTS.map((item) => (
                  <li key={item} className="flex items-start gap-2.5">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-spr-accent" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          </section>

          <section className="mt-14 grid gap-6 sm:grid-cols-3">
            {OFFERINGS.map((item) => {
              const Icon = item.icon;
              return (
                <article
                  key={item.title}
                  className="rounded-2xl border border-spr-border bg-spr-surface p-6 transition hover:bg-spr-elevated"
                >
                  <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-spr-subtle text-spr-accent">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-semibold">{item.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-spr-text-secondary">
                    {item.description}
                  </p>
                </article>
              );
            })}
          </section>
        </main>

        <footer className="border-t border-spr-border bg-spr-surface/70">
          <div className="mx-auto flex max-w-[var(--theme-content-width)] flex-col items-start justify-between gap-2 px-6 py-5 text-xs text-spr-text-muted sm:flex-row sm:items-center">
            <p>
              SPR Infra Homes · Residential &amp; Commercial Developers ·
              Ghaziabad, Uttar Pradesh
            </p>
            <Link
              href="/auth"
              className="font-medium text-spr-text-secondary transition hover:text-spr-text-primary"
            >
              Team Sign-In
            </Link>
          </div>
        </footer>
      </div>
    </ThemeProvider>
  );
}

"use client";

import React, { useState } from "react";
import Image from "next/image";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  Building2,
  Camera,
  ClipboardList,
  HardHat,
  IndianRupee,
  Lock,
  Package,
  ShieldCheck,
  Users,
  X,
} from "lucide-react";
import { TermTooltip } from "@/components/ui/TermTooltip";
import {
  DashboardSitePhotoItem,
  OwnerDashboardData,
  ProjectStatus,
} from "@/models/models";

const PUBLIC_API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const STATUS_BADGE: Record<ProjectStatus, { label: string; className: string }> = {
  planning: { label: "Planning", className: "bg-spr-info/15 text-spr-info" },
  under_construction: {
    label: "Under Construction",
    className: "bg-spr-warning/15 text-spr-warning",
  },
  completed: {
    label: "Completed",
    className: "bg-spr-success/15 text-spr-success",
  },
};

function formatInr(amount: number): string {
  return `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

export function OwnerDashboardClient({
  data,
  ownerName,
}: {
  data: OwnerDashboardData;
  ownerName: string;
}) {
  const [selectedPhoto, setSelectedPhoto] =
    useState<DashboardSitePhotoItem | null>(null);

  const budgetUtilizationPct =
    data.total_estimated_budget > 0
      ? Math.min(
          100,
          Math.round(
            (data.total_expenditure_to_date / data.total_estimated_budget) * 100
          )
        )
      : 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-spr-text-muted">
            Executive Overview
          </p>
          <h1 className="mt-1 text-2xl font-semibold">
            Welcome back, {ownerName}
          </h1>
          <p className="text-sm text-spr-text-secondary">
            Live construction progress, spend vs. budget, site stock alerts, and
            contractor &amp; vendor bills across all Ghaziabad projects.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link
            href="/projects"
            className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3.5 py-2 text-xs font-medium hover:bg-spr-subtle"
          >
            <Building2 className="h-3.5 w-3.5 text-spr-accent" />
            Projects
          </Link>
          <Link
            href="/users"
            className="inline-flex items-center gap-1.5 rounded-xl bg-spr-inverse px-3.5 py-2 text-xs font-medium text-spr-text-inverse hover:opacity-90"
          >
            <Users className="h-3.5 w-3.5" />
            Staff &amp; Roles
          </Link>
        </div>
      </div>

      {/* Top Executive KPI Cards */}
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-spr-text-muted">
              Active Sites & Avg Progress
            </span>
            <HardHat className="h-4 w-4 text-spr-accent" />
          </div>
          <p className="mt-2 text-2xl font-semibold">
            {data.average_completion_percentage}%
          </p>
          <p className="mt-1 text-xs text-spr-text-secondary">
            {data.active_projects_count} active of {data.total_projects} total
            projects
          </p>
        </div>

        <div className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-spr-text-muted">
              Spend vs. Budget
            </span>
            <IndianRupee className="h-4 w-4 text-spr-accent" />
          </div>
          <p className="mt-2 text-2xl font-semibold">
            {formatInr(data.total_expenditure_to_date)}
          </p>
          <p className="mt-1 text-xs text-spr-text-secondary">
            of {formatInr(data.total_estimated_budget)} ({budgetUtilizationPct}%
            utilized)
          </p>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-spr-subtle">
            <div
              className="h-full rounded-full bg-spr-accent"
              style={{ width: `${budgetUtilizationPct}%` }}
            />
          </div>
        </div>

        <div className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-spr-text-muted">
              <TermTooltip
                term="boq"
                label="Stock & BOQ Alerts"
                align="right"
              />
            </span>
            <Package className="h-4 w-4 text-spr-warning" />
          </div>
          <p
            className={`mt-2 text-2xl font-semibold ${
              data.total_low_stock_alerts + data.total_boq_overruns > 0
                ? "text-spr-warning"
                : "text-spr-success"
            }`}
          >
            {data.total_low_stock_alerts} Low · {data.total_boq_overruns}{" "}
            Overrun
          </p>
          <p className="mt-1 text-xs text-spr-text-secondary">
            {data.total_pending_grns_count}{" "}
            <TermTooltip term="grn" label="Gate GRN(s)" align="right" />{" "}
            awaiting verification
          </p>
        </div>

        <div className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-spr-text-muted">
              Pending Contractor &amp; Vendor Bills
            </span>
            <ClipboardList className="h-4 w-4 text-spr-info" />
          </div>
          <p className="mt-2 text-2xl font-semibold">
            {formatInr(data.total_pending_bills_amount)}
          </p>
          <p className="mt-1 text-xs text-spr-text-secondary">
            {data.total_pending_bills_count} bill(s) awaiting approval or payout
          </p>
        </div>
      </section>

      {/* Project Progress & Spend vs Budget Cards */}
      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold">
            Ghaziabad Portfolio — Progress & Budget Control
          </h2>
          <span className="text-xs text-spr-text-muted">
            Materials: {formatInr(data.total_material_spend)} · Contractors:{" "}
            {formatInr(data.total_contractor_paid)} · Vendors Paid:{" "}
            {formatInr(data.total_vendor_paid ?? 0)}
          </span>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          {data.projects.map((p) => {
            const badge = STATUS_BADGE[p.status];
            const spendPct =
              p.total_estimated_budget > 0
                ? Math.min(
                    100,
                    Math.round(
                      (p.total_expenditure_to_date / p.total_estimated_budget) *
                        100
                    )
                  )
                : 0;

            return (
              <article
                key={p.project_id}
                className="flex flex-col justify-between rounded-xl border border-spr-border bg-spr-subtle p-4"
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="font-mono text-[11px] font-semibold text-spr-text-muted">
                        {p.project_code} · {p.floor_count} levels
                      </span>
                      <h3 className="text-base font-semibold">
                        {p.project_name}
                      </h3>
                    </div>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${badge.className}`}
                    >
                      {badge.label}
                    </span>
                  </div>

                  {/* Construction Completion Bar */}
                  <div className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="text-spr-text-secondary">
                        Construction ({p.completed_milestones}/
                        {p.total_milestones} stages · {p.in_progress_milestones}{" "}
                        active)
                      </span>
                      <span className="font-mono font-semibold">
                        {p.overall_completion_percentage}%
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-spr-surface">
                      <div
                        className="h-full rounded-full bg-spr-accent"
                        style={{ width: `${p.overall_completion_percentage}%` }}
                      />
                    </div>
                  </div>

                  {/* Spend vs Budget Bar */}
                  <div className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="text-spr-text-secondary">
                        Spend vs Budget
                      </span>
                      <span className="font-mono font-semibold">
                        {formatInr(p.total_expenditure_to_date)} /{" "}
                        {formatInr(p.total_estimated_budget)}
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-spr-surface">
                      <div
                        className="h-full rounded-full bg-spr-inverse"
                        style={{ width: `${spendPct}%` }}
                      />
                    </div>
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-spr-border pt-3 text-xs">
                  <div className="flex flex-wrap gap-2">
                    {p.low_stock_alerts_count > 0 && (
                      <span className="rounded-full bg-spr-warning/15 px-2 py-0.5 font-medium text-spr-warning">
                        {p.low_stock_alerts_count} Low Stock
                      </span>
                    )}
                    {p.pending_bills_count > 0 && (
                      <span className="rounded-full bg-spr-info/15 px-2 py-0.5 font-medium text-spr-info">
                        {p.pending_bills_count} Bills Due
                      </span>
                    )}
                  </div>

                  <div className="flex items-center gap-3 font-medium text-spr-text-link">
                    <Link
                      href={`/construction?projectId=${p.project_id}`}
                      className="hover:underline"
                    >
                      Site Logs
                    </Link>
                    <Link
                      href={`/inventory?projectId=${p.project_id}`}
                      className="hover:underline"
                    >
                      Stock
                    </Link>
                    <Link
                      href={`/contractors?projectId=${p.project_id}`}
                      className="hover:underline"
                    >
                      Payouts
                    </Link>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      </section>

      {/* Two-Column Stock Summary + Pending Contractor Bills */}
      <div className="grid min-w-0 gap-6 lg:grid-cols-2">
        <section className="min-w-0 overflow-hidden rounded-2xl border border-spr-border bg-spr-surface p-4 sm:p-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold">
              Live On-Site Material Stock (Key Items & Alerts)
            </h2>
            <Link
              href="/inventory"
              className="inline-flex shrink-0 items-center gap-1 text-xs font-medium text-spr-text-link hover:underline"
            >
              Open Inventory <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {data.key_stock_summary.length === 0 ? (
            <p className="text-sm text-spr-text-muted">
              No stock ledger entries recorded yet.
            </p>
          ) : (
            <div className="space-y-2.5">
              {data.key_stock_summary.map((item) => (
                <div
                  key={`${item.project_id}-${item.material_id}`}
                  className="flex min-w-0 items-center justify-between gap-3 rounded-xl border border-spr-border bg-spr-subtle px-3.5 py-2.5 text-sm"
                >
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium">{item.material_name}</p>
                    <p className="truncate text-xs text-spr-text-muted">
                      {item.project_code} · Threshold: {item.low_stock_threshold}{" "}
                      {item.unit}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <span className="font-mono text-xs font-semibold">
                      {item.live_stock_qty} {item.unit}
                    </span>
                    {item.is_low_stock ? (
                      <span className="inline-flex items-center gap-1 rounded-full bg-spr-warning/15 px-2 py-0.5 text-[11px] font-medium text-spr-warning">
                        <AlertTriangle className="h-3 w-3" />
                        Low
                      </span>
                    ) : (
                      <span className="rounded-full bg-spr-success/15 px-2 py-0.5 text-[11px] font-medium text-spr-success">
                        OK
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="min-w-0 overflow-hidden rounded-2xl border border-spr-border bg-spr-surface p-4 sm:p-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold">
              Pending Contractor &amp; Vendor Bills
            </h2>
            <Link
              href="/contractors"
              className="inline-flex shrink-0 items-center gap-1 text-xs font-medium text-spr-text-link hover:underline"
            >
              Contractors <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>

          {data.pending_bills.length === 0 ? (
            <p className="text-sm text-spr-text-muted">
              No pending contractor or vendor bills across active sites.
            </p>
          ) : (
            <div className="space-y-2.5">
              {data.pending_bills.map((bill) => (
                <Link
                  key={`${bill.bill_category ?? "contractor"}-${bill.bill_id}`}
                  href={
                    bill.bill_category === "vendor"
                      ? `/vendors?projectId=${bill.project_id}`
                      : `/contractors?projectId=${bill.project_id}`
                  }
                  className="flex min-w-0 items-center justify-between gap-3 rounded-xl border border-spr-border bg-spr-subtle px-3.5 py-2.5 text-sm transition hover:bg-spr-elevated"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold">
                        {bill.bill_number}
                      </span>
                      <span className="text-xs text-spr-text-muted">
                        {bill.project_code}
                      </span>
                    </div>
                    <p className="truncate font-medium">{bill.vendor_name}</p>
                    {bill.milestone_label && (
                      <p className="flex max-w-full items-center gap-1 text-[11px] text-spr-text-muted">
                        {bill.milestone_gate_passed ? (
                          <ShieldCheck className="h-3 w-3 shrink-0 text-spr-success" />
                        ) : (
                          <Lock className="h-3 w-3 shrink-0 text-spr-warning" />
                        )}
                        <span className="truncate">{bill.milestone_label}</span>
                      </p>
                    )}
                  </div>
                  <div className="shrink-0 text-right">
                    <p className="font-mono text-xs font-semibold">
                      {formatInr(bill.balance_remaining)}
                    </p>
                    <span
                      className={`mt-1 inline-block rounded-full px-2 py-0.5 text-[10px] font-medium ${
                        bill.status === "pending_approval"
                          ? "bg-spr-warning/15 text-spr-warning"
                          : "bg-spr-info/15 text-spr-info"
                      }`}
                    >
                      {bill.status === "pending_approval"
                        ? "Needs Approval"
                        : "Ready for Payout"}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Recent Site Photo Feed */}
      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Camera className="h-5 w-5 text-spr-accent" />
            <h2 className="text-base font-semibold">
              Recent Site Photo Feed Across Projects
            </h2>
          </div>
          <Link
            href="/construction"
            className="inline-flex items-center gap-1 text-xs font-medium text-spr-text-link hover:underline"
          >
            View All Logs <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {data.recent_photos.length === 0 ? (
          <p className="text-sm text-spr-text-muted">
            No timestamped site progress photos uploaded yet. Photos captured by
            Site Engineers in Construction Logs appear here automatically.
          </p>
        ) : (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {data.recent_photos.map((photo) => (
              <button
                key={photo.photo_id}
                type="button"
                onClick={() => setSelectedPhoto(photo)}
                className="overflow-hidden rounded-xl border border-spr-border bg-spr-subtle text-left transition hover:bg-spr-elevated"
              >
                <Image
                  src={`${PUBLIC_API_URL}${photo.image_url}`}
                  alt={photo.caption ?? photo.stage_name}
                  width={360}
                  height={220}
                  unoptimized
                  className="h-32 w-full object-cover"
                />
                <div className="space-y-0.5 p-2.5">
                  <p className="font-mono text-[10px] font-semibold text-spr-accent">
                    {photo.project_code}
                    {photo.floor_name ? ` · ${photo.floor_name}` : ""}
                  </p>
                  <p className="truncate text-xs font-medium">
                    {photo.caption ?? photo.stage_name}
                  </p>
                  <p className="text-[10px] text-spr-text-muted">
                    {photo.uploaded_by_name} ·{" "}
                    {new Date(photo.captured_at).toLocaleDateString("en-IN", {
                      timeZone: "Asia/Kolkata",
                    })}
                  </p>
                </div>
              </button>
            ))}
          </div>
        )}
      </section>

      {/* Lightbox Modal */}
      {selectedPhoto && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Site progress photo preview"
          className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/75 p-4"
        >
          <div className="w-full max-w-2xl rounded-2xl border border-spr-border bg-spr-surface p-4">
            <div className="mb-3 flex items-center justify-between gap-3">
              <div>
                <p className="font-mono text-xs text-spr-accent">
                  {selectedPhoto.project_name}
                  {selectedPhoto.floor_name
                    ? ` · ${selectedPhoto.floor_name}`
                    : ""}
                </p>
                <h3 className="text-sm font-semibold">
                  {selectedPhoto.caption ?? selectedPhoto.stage_name}
                </h3>
              </div>
              <button
                type="button"
                aria-label="Close"
                onClick={() => setSelectedPhoto(null)}
                className="rounded-lg border border-spr-border bg-spr-subtle p-1.5"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <Image
              src={`${PUBLIC_API_URL}${selectedPhoto.image_url}`}
              alt={selectedPhoto.caption ?? selectedPhoto.stage_name}
              width={800}
              height={540}
              unoptimized
              className="max-h-[70vh] w-full rounded-xl bg-spr-subtle object-contain"
            />
          </div>
        </div>
      )}
    </div>
  );
}

"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  Banknote,
  CheckCircle2,
  Download,
  FileText,
  IndianRupee,
  Loader2,
  Plus,
  RefreshCw,
  Send,
  UserCheck,
  Users,
  X,
} from "lucide-react";
import { UserRole } from "@/models/models";
import { useActiveProject } from "@/context/ActiveProjectContext";
import {
  SendNotificationModal,
  SendNotificationPreset,
} from "@/components/notifications/SendNotificationModal";
import { KpiCard } from "@/components/ui/KpiCard";
import { ManageMasterLink } from "@/components/ui/ManageMasterLink";
import { TermTooltip } from "@/components/ui/TermTooltip";
import { UnderlineTabs } from "@/components/ui/UnderlineTabs";
import {
  downloadDemandLetterPdf,
  downloadPaymentReceiptPdf,
  fetchProjectCollectionsBoard,
  recordBuyerPayment,
  runProjectDemandTrigger,
  upsertBuyerKyc,
} from "@/controllers/collectionController";
import { optionLabel, optionsByCategory } from "@/controllers/masterController";
import {
  ContractorPaymentMode,
  DemandLetterItem,
  DemandLetterStatus,
  MasterOption,
  ProjectCollectionBoard,
  ProjectSummary,
} from "@/models/models";
import { ApiError } from "@/utils/api";
import {
  sanitizeIndianMobileInput,
  validateIndianMobile,
  validateOptionalAadhaarLast4,
  validateOptionalEmail,
  validateOptionalIndianMobile,
  validateOptionalPan,
  validateRequiredText,
} from "@/utils/validators";

const FALLBACK_MODE_LABELS: Record<string, string> = {
  neft_rtgs: "NEFT / RTGS",
  cheque: "Cheque",
  upi: "UPI",
  cash: "Cash",
};

const DEMAND_STATUS_BADGE: Record<
  DemandLetterStatus,
  { label: string; className: string }
> = {
  issued: {
    label: "Issued",
    className: "bg-spr-info/15 text-spr-info",
  },
  partially_paid: {
    label: "Partial Paid",
    className: "bg-spr-warning/15 text-spr-warning",
  },
  paid: {
    label: "Settled",
    className: "bg-spr-success/15 text-spr-success",
  },
  cancelled: {
    label: "Cancelled",
    className: "bg-spr-subtle text-spr-text-muted",
  },
};

function formatInr(amount: number): string {
  return `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

type CollectionsTab = "ledger" | "demands" | "receipts" | "kyc";

export function CollectionsManagerClient({
  projects,
  initialBoard,
  masterOptions = [],
  userRole = "accounts_sales",
}: {
  projects: ProjectSummary[];
  initialBoard: ProjectCollectionBoard | null;
  masterOptions?: MasterOption[];
  userRole?: UserRole;
}) {
  const isOwner = userRole === "owner";
  const paymentModeOptions = optionsByCategory(masterOptions, "payment_mode");
  const effectivePaymentModes =
    paymentModeOptions.length > 0
      ? paymentModeOptions.map((o) => ({ code: o.code, label: o.label }))
      : Object.entries(FALLBACK_MODE_LABELS).map(([code, label]) => ({
          code,
          label,
        }));
  const modeLabel = (code: string) =>
    optionLabel(masterOptions, "payment_mode", code, FALLBACK_MODE_LABELS);
  const { activeProjectId } = useActiveProject();
  const lastProjectIdRef = useRef<number>(initialBoard?.project_id ?? 0);
  const [board, setBoard] = useState<ProjectCollectionBoard | null>(
    initialBoard
  );
  const [activeTab, setActiveTab] = useState<CollectionsTab>("ledger");
  const [loading, setLoading] = useState(false);
  const [syncingDemands, setSyncingDemands] = useState(false);
  const [downloadingKey, setDownloadingKey] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [bannerMsg, setBannerMsg] = useState<string | null>(null);
  const [notifyPreset, setNotifyPreset] =
    useState<SendNotificationPreset | null>(null);

  const [modalMode, setModalMode] = useState<null | "kyc" | "payment">(null);

  // Buyer KYC form states
  const [kUnitId, setKUnitId] = useState(() =>
    String(initialBoard?.unit_ledger[0]?.unit_id ?? "")
  );
  const [kName, setKName] = useState("");
  const [kPhone, setKPhone] = useState("");
  const [kEmail, setKEmail] = useState("");
  const [kPan, setKPan] = useState("");
  const [kAadhaar, setKAadhaar] = useState("");
  const [kAddress, setKAddress] = useState("");
  const [kCoName, setKCoName] = useState("");
  const [kCoPhone, setKCoPhone] = useState("");
  const [kCoPan, setKCoPan] = useState("");
  const [kNotes, setKNotes] = useState("");

  // Split-mode Payment form states
  const [pUnitId, setPUnitId] = useState(() =>
    String(initialBoard?.unit_ledger[0]?.unit_id ?? "")
  );
  const [pDemandId, setPDemandId] = useState("");
  const [pDate, setPDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [pAmount, setPAmount] = useState("");
  const [pMode, setPMode] = useState<ContractorPaymentMode>(
    effectivePaymentModes[0]?.code ?? "neft_rtgs"
  );
  const [pRef, setPRef] = useState("");
  const [pBank, setPBank] = useState("");
  const [pOverrideCap, setPOverrideCap] = useState(false);
  const [pNotes, setPNotes] = useState("");

  const openDemandsForPayUnit = useMemo(() => {
    const unitNum = Number(pUnitId);
    if (!board || !unitNum) return [];
    return board.demand_letters.filter(
      (d) =>
        d.unit_id === unitNum &&
        d.balance_remaining > 0 &&
        d.status !== "cancelled"
    );
  }, [board, pUnitId]);

  const selectProject = useCallback(async (projectId: number) => {
    setLoading(true);
    setError(null);
    setBannerMsg(null);
    try {
      const next = await fetchProjectCollectionsBoard(projectId);
      setBoard(next);
      setKUnitId(String(next.unit_ledger[0]?.unit_id ?? ""));
      setPUnitId(String(next.unit_ledger[0]?.unit_id ?? ""));
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to load buyer collections board."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!activeProjectId || activeProjectId === lastProjectIdRef.current) return;
    lastProjectIdRef.current = activeProjectId;
    void selectProject(activeProjectId);
  }, [activeProjectId, selectProject]);

  const reloadBoard = async () => {
    if (!board) return;
    setBoard(await fetchProjectCollectionsBoard(board.project_id));
  };

  const handleSyncDemands = async () => {
    if (!board) return;
    setSyncingDemands(true);
    setError(null);
    setBannerMsg(null);
    try {
      const res = await runProjectDemandTrigger(board.project_id);
      await reloadBoard();
      setBannerMsg(
        res.demands_created > 0
          ? `Created ${res.demands_created} new Payment Reminder(s): ${res.created_demand_numbers.join(", ")}`
          : "All approved work stages & due installments already have Payment Reminders."
      );
      if (res.demands_created > 0) setActiveTab("demands");
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to trigger milestone demand sync."
      );
    } finally {
      setSyncingDemands(false);
    }
  };

  const openKycModal = (unitId?: number) => {
    if (!board) return;
    const targetId = unitId ?? board.unit_ledger[0]?.unit_id ?? 0;
    const existing = board.buyers.find((b) => b.unit_id === targetId);
    const ledgerRow = board.unit_ledger.find((u) => u.unit_id === targetId);
    setKUnitId(String(targetId || ""));
    setKName(
      existing?.full_name ??
        (ledgerRow && ledgerRow.buyer_name !== "Pending KYC"
          ? ledgerRow.buyer_name
          : "")
    );
    setKPhone(existing?.phone ?? "");
    setKEmail(existing?.email ?? "");
    setKPan(existing?.pan_number ?? "");
    setKAadhaar(existing?.aadhaar_last4 ?? "");
    setKAddress(existing?.address ?? "");
    setKCoName(existing?.co_applicant_name ?? "");
    setKCoPhone(existing?.co_applicant_phone ?? "");
    setKCoPan(existing?.co_applicant_pan ?? "");
    setKNotes(existing?.notes ?? "");
    setError(null);
    setModalMode("kyc");
  };

  const openPaymentModal = (unitId?: number, demand?: DemandLetterItem) => {
    if (!board) return;
    const targetUnitId =
      demand?.unit_id ?? unitId ?? board.unit_ledger[0]?.unit_id ?? 0;
    setPUnitId(String(targetUnitId || ""));
    setPDemandId(demand ? String(demand.id) : "");
    setPAmount(demand ? String(demand.balance_remaining) : "");
    setPMode("neft_rtgs");
    setPRef("");
    setPBank("");
    setPOverrideCap(false);
    setPNotes("");
    setError(null);
    setModalMode("payment");
  };

  const handleSaveKyc = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board || !kUnitId) return;
    const nameCheck = validateRequiredText(kName, "Primary buyer name", 2);
    if (nameCheck.error) {
      setError(nameCheck.error);
      return;
    }
    const phoneCheck = validateIndianMobile(kPhone, "Mobile number");
    if (phoneCheck.error) {
      setError(phoneCheck.error);
      return;
    }
    const emailCheck = validateOptionalEmail(kEmail, "Email");
    if (emailCheck.error) {
      setError(emailCheck.error);
      return;
    }
    const panCheck = validateOptionalPan(kPan, "PAN");
    if (panCheck.error) {
      setError(panCheck.error);
      return;
    }
    const aadhaarCheck = validateOptionalAadhaarLast4(kAadhaar);
    if (aadhaarCheck.error) {
      setError(aadhaarCheck.error);
      return;
    }
    const coPhoneCheck = validateOptionalIndianMobile(
      kCoPhone,
      "Co-applicant phone"
    );
    if (coPhoneCheck.error) {
      setError(coPhoneCheck.error);
      return;
    }
    const coPanCheck = validateOptionalPan(kCoPan, "Co-applicant PAN");
    if (coPanCheck.error) {
      setError(coPanCheck.error);
      return;
    }

    setSaving(true);
    setError(null);
    try {
      await upsertBuyerKyc(board.project_id, {
        unit_id: Number(kUnitId),
        full_name: nameCheck.value,
        phone: phoneCheck.value,
        email: emailCheck.value,
        pan_number: panCheck.value,
        aadhaar_last4: aadhaarCheck.value,
        address: kAddress.trim() || null,
        co_applicant_name: kCoName.trim() || null,
        co_applicant_phone: coPhoneCheck.value,
        co_applicant_pan: coPanCheck.value,
        notes: kNotes.trim() || null,
      });
      await reloadBoard();
      setModalMode(null);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to save Buyer KYC."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleSavePayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board || !pUnitId) return;
    setSaving(true);
    setError(null);
    try {
      const created = await recordBuyerPayment(board.project_id, {
        unit_id: Number(pUnitId),
        demand_letter_id: pDemandId ? Number(pDemandId) : null,
        payment_date: pDate,
        amount_received: Number(pAmount),
        payment_mode: pMode,
        reference_number: pRef || null,
        bank_name: pBank || null,
        override_balance_cap: pOverrideCap,
        notes: pNotes || null,
      });
      await reloadBoard();
      setBannerMsg(
        `Recorded ${formatInr(created.amount_received)} · Receipt ${created.receipt_number} ready for PDF download.`
      );
      setModalMode(null);
      setActiveTab("receipts");
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to record buyer payment."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDownloadPdf = async (
    kind: "demand" | "receipt",
    id: number,
    docNum: string
  ) => {
    const key = `${kind}-${id}`;
    setDownloadingKey(key);
    setError(null);
    try {
      if (kind === "demand") {
        await downloadDemandLetterPdf(id, docNum);
      } else {
        await downloadPaymentReceiptPdf(id, docNum);
      }
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to export PDF."
      );
    } finally {
      setDownloadingKey(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            Buyer Payments &amp; Reminders
          </h1>
          <p className="text-sm text-spr-text-secondary">
            Payment reminders after stage approval, buyer ID details, receipts,
            and due balances
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={!board || syncingDemands}
            onClick={handleSyncDemands}
            className="inline-flex shrink-0 whitespace-nowrap items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs font-medium hover:bg-spr-subtle disabled:opacity-50"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 text-spr-accent ${syncingDemands ? "animate-spin" : ""}`}
            />
            Create Due Reminders
          </button>
          <button
            type="button"
            disabled={!board || board.unit_ledger.length === 0}
            onClick={() => openKycModal()}
            className="inline-flex shrink-0 whitespace-nowrap items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs font-medium hover:bg-spr-subtle disabled:opacity-50"
          >
            <UserCheck className="h-3.5 w-3.5" />
            Buyer Details
          </button>
          <button
            type="button"
            disabled={!board || board.unit_ledger.length === 0}
            onClick={() => openPaymentModal()}
            className="inline-flex shrink-0 whitespace-nowrap items-center gap-1.5 rounded-xl bg-spr-accent px-3.5 py-2 text-xs font-medium text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-50"
          >
            <Plus className="h-3.5 w-3.5" />
            Receive Payment
          </button>
        </div>
      </div>

      {/* KPI Strip */}
      {loading && (
        <div className="flex items-center gap-2 rounded-2xl border border-spr-border bg-spr-surface px-4 py-3 text-xs text-spr-text-muted">
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
          Loading buyer collections...
        </div>
      )}

      {projects.length === 0 || !board ? (
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-6 text-sm text-spr-text-secondary">
          Create a project first to track demand letters and buyer collections.
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <KpiCard
            variant="solid-indigo"
            size="sm"
            label={
              <TermTooltip
                term="kpi_buyer_total_value"
                label={`Total Flat Value (${board.booked_units_count})`}
                align="left"
              />
            }
            value={formatInr(board.total_receivable)}
            icon={<FileText className="h-4 w-4" />}
          />
          <KpiCard
            variant="solid-emerald"
            size="sm"
            label={
              <TermTooltip
                term="kpi_buyer_received"
                label="Received Till Now"
                align="left"
              />
            }
            value={formatInr(board.total_collected)}
            icon={<Banknote className="h-4 w-4" />}
          />
          <KpiCard
            variant="solid-terracotta"
            size="sm"
            label={
              <TermTooltip
                term="kpi_buyer_balance_left"
                label="Balance Left"
                align="right"
              />
            }
            value={formatInr(board.pending_balance)}
            icon={<IndianRupee className="h-4 w-4" />}
          />
          <KpiCard
            variant={board.overdue_demands_count > 0 ? "tint-error" : "tint-success"}
            size="sm"
            label={
              <TermTooltip
                term="kpi_buyer_overdue"
                label="Overdue Reminders"
                align="right"
              />
            }
            value={formatInr(board.overdue_amount)}
            subtitle={
              board.overdue_demands_count > 0
                ? `${board.overdue_demands_count} overdue reminder(s)`
                : "No overdue payments"
            }
            icon={<AlertTriangle className="h-4 w-4" />}
          />
        </div>
      )}

      {bannerMsg && (
        <div className="flex items-start gap-2 rounded-xl border border-spr-success/40 bg-spr-success/10 p-3 text-sm text-spr-success">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{bannerMsg}</span>
        </div>
      )}

      {error && !modalMode && (
        <div className="flex items-start gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Section View Tabs */}
      <UnderlineTabs
        ariaLabel="Collections sections"
        activeId={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "ledger", label: "Flat Payment Summary", icon: IndianRupee },
          {
            id: "demands",
            label: "Payment Reminders",
            icon: FileText,
            count: board?.demand_letters.length,
          },
          {
            id: "receipts",
            label: "Payment Receipts",
            icon: Banknote,
            count: board?.payments.length,
          },
          {
            id: "kyc",
            label: "Buyer Details & ID",
            icon: Users,
            count: board?.buyers.length,
          },
        ]}
      />

      {board && activeTab === "ledger" && (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          {board.unit_ledger.length === 0 ? (
            <p className="text-sm text-spr-text-secondary">
              No booked or sold units found in {board.project_name}. Mark a
              unit as Booked in Unit Sales Matrix to track buyer collections.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-spr-border">
              <table className="w-full text-left text-sm">
                <thead className="bg-spr-table-header text-[11px] font-bold uppercase tracking-wider text-spr-table-header-text">
                  <tr>
                    <th className="py-3 pl-4 pr-4">Unit</th>
                    <th className="py-3 pr-4">
                      <TermTooltip
                        term="kyc"
                        label="Buyer / Co-Applicant KYC"
                        align="left"
                      />
                    </th>
                    <th className="py-3 pr-4 text-right">Agreed Cost</th>
                    <th className="py-3 pr-4 text-right">Demanded</th>
                    <th className="py-3 pr-4 text-right">Collected</th>
                    <th className="py-3 pr-4 text-right">Balance Due</th>
                    <th className="py-3 pr-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-spr-border/60">
                  {board.unit_ledger.map((row) => (
                    <tr key={row.unit_id} className="hover:bg-spr-subtle/50">
                      <td className="py-3 pl-4 pr-4">
                        <span className="font-mono font-bold text-spr-accent">
                          {row.unit_number}
                        </span>
                        <p className="text-xs text-spr-text-muted">
                          {row.floor_name}
                        </p>
                      </td>
                      <td className="py-3 pr-4">
                        <p className="font-semibold">{row.buyer_name}</p>
                        {row.co_applicant_name && (
                          <p className="text-xs text-spr-text-muted">
                            Co: {row.co_applicant_name}
                          </p>
                        )}
                        {row.has_overdue && (
                          <span className="mt-1 inline-flex items-center gap-1 rounded-full bg-spr-error/15 px-2 py-0.5 text-[11px] font-medium text-spr-error">
                            <AlertTriangle className="h-3 w-3" />
                            Overdue {formatInr(row.overdue_amount)}
                          </span>
                        )}
                      </td>
                      <td className="py-3 pr-4 text-right font-mono text-xs font-semibold tabular-nums">
                        {formatInr(row.total_unit_cost)}
                      </td>
                      <td className="py-3 pr-4 text-right font-mono text-xs tabular-nums">
                        {formatInr(row.total_demanded)}
                      </td>
                      <td className="py-3 pr-4 text-right font-mono text-xs font-bold tabular-nums text-spr-success">
                        {formatInr(row.total_collected)}
                      </td>
                      <td className="py-3 pr-4 text-right font-mono text-xs font-extrabold tabular-nums text-spr-warning">
                        {formatInr(row.balance_due)}
                      </td>
                      <td className="py-3 pr-4 text-right">
                        <div className="inline-flex gap-1.5">
                          <button
                            type="button"
                            onClick={() => openKycModal(row.unit_id)}
                            className="rounded-lg border border-spr-border px-2.5 py-1 text-xs font-medium hover:bg-spr-subtle"
                          >
                            KYC
                          </button>
                          <button
                            type="button"
                            onClick={() => openPaymentModal(row.unit_id)}
                            className="rounded-lg bg-spr-accent px-2.5 py-1 text-xs font-medium text-spr-text-inverse"
                          >
                            Pay
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {board && activeTab === "demands" && (
        <section className="space-y-3">
          {board.demand_letters.length === 0 ? (
            <div className="rounded-2xl border border-spr-border bg-spr-surface p-6 text-sm text-spr-text-secondary">
              No Demand Letters issued yet. Click &quot;Sync Milestone
              Demands&quot; after construction milestones reach 100% and are
              Owner-verified, or assign CLP schedules in Unit Sales Matrix.
            </div>
          ) : (
            board.demand_letters.map((d) => {
              const badge = DEMAND_STATUS_BADGE[d.status];
              const dlKey = `demand-${d.id}`;
              return (
                <article
                  key={d.id}
                  className="rounded-2xl border border-spr-border bg-spr-surface p-5"
                >
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-spr-accent">
                          {d.demand_number}
                        </span>
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${badge.className}`}
                        >
                          {badge.label}
                        </span>
                        {d.is_overdue && (
                          <span className="inline-flex items-center gap-1 rounded-full bg-spr-error/15 px-2.5 py-0.5 text-[11px] font-medium text-spr-error">
                            <AlertTriangle className="h-3 w-3" />
                            Overdue
                          </span>
                        )}
                      </div>
                      <h3 className="mt-1 text-base font-semibold">
                        Unit {d.unit_number} · {d.buyer_name}
                      </h3>
                      <p className="text-xs text-spr-text-secondary">
                        Milestone: <strong>{d.milestone_label}</strong> · Issued:{" "}
                        {d.demand_date} · Due: {d.due_date}
                      </p>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          setNotifyPreset({
                            title: `Notify Buyer (${d.demand_number})`,
                            eventKey: d.is_overdue
                              ? "demand_payment_overdue"
                              : "demand_letter_issued",
                            projectId: d.project_id,
                            defaultMode: "spr_whatsapp_with_sms_fallback",
                            recipientName: d.buyer_name,
                            recipientPhone: d.buyer_phone ?? "",
                            recipientRole: "buyer",
                            referenceType: "demand_letter",
                            referenceId: d.id,
                            initialMessage: `SPR Demand Notice ${d.demand_number} (${d.project_name} - Unit ${d.unit_number}): Milestone '${d.milestone_label}' completed. Installment Balance: ${formatInr(d.balance_remaining)} due by ${d.due_date}.`,
                          })
                        }
                        className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-subtle px-3 py-1.5 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                      >
                        <Send className="h-3.5 w-3.5 text-spr-accent" />
                        Notify / Share
                      </button>
                      <button
                        type="button"
                        disabled={downloadingKey === dlKey}
                        onClick={() =>
                          handleDownloadPdf("demand", d.id, d.demand_number)
                        }
                        className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-subtle px-3 py-1.5 text-xs font-medium hover:bg-spr-elevated"
                      >
                        {downloadingKey === dlKey ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Download className="h-3.5 w-3.5" />
                        )}
                        Demand PDF
                      </button>
                      {d.balance_remaining > 0 && d.status !== "cancelled" && (
                        <button
                          type="button"
                          onClick={() => openPaymentModal(d.unit_id, d)}
                          className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-3 py-1.5 text-xs font-medium text-spr-text-inverse"
                        >
                          <Banknote className="h-3.5 w-3.5" />
                          Collect Payment
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="mt-3 grid grid-cols-3 gap-3 rounded-xl bg-spr-subtle p-3 text-xs">
                    <div>
                      <span className="text-spr-text-muted">Demand Amount</span>
                      <p className="font-mono font-semibold">
                        {formatInr(d.demand_amount)}
                      </p>
                    </div>
                    <div>
                      <span className="text-spr-text-muted">Collected</span>
                      <p className="font-mono font-semibold text-spr-success">
                        {formatInr(d.amount_paid)}
                      </p>
                    </div>
                    <div>
                      <span className="text-spr-text-muted">Balance</span>
                      <p className="font-mono font-semibold text-spr-warning">
                        {formatInr(d.balance_remaining)}
                      </p>
                    </div>
                  </div>
                </article>
              );
            })
          )}
        </section>
      )}

      {board && activeTab === "receipts" && (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          {board.payments.length === 0 ? (
            <p className="text-sm text-spr-text-secondary">
              No buyer payment receipts recorded yet.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-spr-border">
              <table className="w-full text-left text-sm">
                <thead className="bg-spr-table-header text-[11px] font-bold uppercase tracking-wider text-spr-table-header-text">
                  <tr>
                    <th className="py-3 pl-4 pr-4">Receipt #</th>
                    <th className="py-3 pr-4">Date</th>
                    <th className="py-3 pr-4">Unit / Buyer</th>
                    <th className="py-3 pr-4">Mode & Ref</th>
                    <th className="py-3 pr-4 text-right">Amount</th>
                    <th className="py-3 pr-4 text-right">PDF</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-spr-border/60">
                  {board.payments.map((p) => {
                    const dlKey = `receipt-${p.id}`;
                    return (
                      <tr key={p.id} className="hover:bg-spr-subtle/50">
                        <td className="py-3 pl-4 pr-4 font-mono text-xs font-bold text-spr-accent">
                          {p.receipt_number}
                        </td>
                        <td className="py-3 pr-4 text-xs">{p.payment_date}</td>
                        <td className="py-3 pr-4">
                          <span className="font-medium">
                            {p.unit_number} · {p.buyer_name}
                          </span>
                          {p.demand_number && (
                            <p className="font-mono text-[11px] text-spr-text-muted">
                              Against {p.demand_number}
                            </p>
                          )}
                        </td>
                        <td className="py-3 pr-4 text-xs">
                          {modeLabel(p.payment_mode)}
                          {p.reference_number ? ` · ${p.reference_number}` : ""}
                          {p.bank_name ? ` (${p.bank_name})` : ""}
                        </td>
                        <td className="py-3 pr-4 text-right font-mono font-semibold text-spr-success">
                          {formatInr(p.amount_received)}
                        </td>
                        <td className="py-3 text-right">
                          <div className="inline-flex items-center gap-1.5">
                            <button
                              type="button"
                              onClick={() =>
                                setNotifyPreset({
                                  title: `Share Receipt ${p.receipt_number}`,
                                  eventKey: "payment_receipt_issued",
                                  projectId: p.project_id,
                                  defaultMode: "spr_whatsapp_with_sms_fallback",
                                  recipientName: p.buyer_name,
                                  recipientPhone: p.buyer_phone ?? "",
                                  recipientRole: "buyer",
                                  referenceType: "buyer_payment",
                                  referenceId: p.id,
                                  initialMessage: `SPR Infra Homes Receipt ${p.receipt_number} (${p.project_name} - Unit ${p.unit_number}): Received ${formatInr(p.amount_received)} via ${modeLabel(p.payment_mode)} on ${p.payment_date}.${p.reference_number ? ` Ref: ${p.reference_number}.` : ""}`,
                                })
                              }
                              className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                            >
                              <Send className="h-3 w-3 text-spr-accent" />
                              Share
                            </button>
                            <button
                              type="button"
                              disabled={downloadingKey === dlKey}
                              onClick={() =>
                                handleDownloadPdf(
                                  "receipt",
                                  p.id,
                                  p.receipt_number
                                )
                              }
                              className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-xs font-medium hover:bg-spr-elevated"
                            >
                              {downloadingKey === dlKey ? (
                                <Loader2 className="h-3 w-3 animate-spin" />
                              ) : (
                                <Download className="h-3 w-3" />
                              )}
                              Receipt
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {board && activeTab === "kyc" && (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          {board.buyers.length === 0 ? (
            <p className="text-sm text-spr-text-secondary">
              No Buyer KYC profiles registered yet. Click &quot;Buyer KYC&quot;
              to capture primary buyer & co-applicant KYC details for a booked
              unit.
            </p>
          ) : (
            <div className="grid gap-3 md:grid-cols-2">
              {board.buyers.map((b) => (
                <article
                  key={b.id}
                  className="rounded-xl border border-spr-border bg-spr-subtle p-4"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="font-mono text-xs font-semibold text-spr-accent">
                        Unit {b.unit_number} ({b.floor_name})
                      </span>
                      <h3 className="mt-0.5 font-semibold">{b.full_name}</h3>
                      {b.co_applicant_name && (
                        <p className="text-xs text-spr-text-secondary">
                          Co-Applicant: {b.co_applicant_name}
                        </p>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => openKycModal(b.unit_id)}
                      className="rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1 text-xs font-medium"
                    >
                      Edit KYC
                    </button>
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-spr-text-secondary">
                    <div>Phone: {b.phone}</div>
                    <div>PAN: {b.pan_number ?? "-"}</div>
                    <div>Aadhaar Last-4: {b.aadhaar_last4 ?? "-"}</div>
                    <div>Email: {b.email ?? "-"}</div>
                  </div>
                  {b.address && (
                    <p className="mt-2 text-xs text-spr-text-muted">
                      {b.address}
                    </p>
                  )}
                </article>
              ))}
            </div>
          )}
        </section>
      )}

      {/* Modals */}
      {modalMode && board && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="collections-modal-title"
          className="fixed inset-0 z-50 flex items-end justify-center bg-spr-inverse/60 p-0 sm:items-center sm:p-4"
        >
          <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-2xl border border-spr-border bg-spr-surface p-6 sm:rounded-2xl">
            <div className="flex items-center justify-between">
              <h2 id="collections-modal-title" className="text-lg font-semibold">
                {modalMode === "kyc" ? (
                  <TermTooltip
                    term="kyc"
                    label="Buyer &amp; Joint Buyer Details"
                    align="left"
                  />
                ) : (
                  "Receive Buyer Payment"
                )}
              </h2>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setModalMode(null)}
                className="rounded-lg border border-spr-border bg-spr-subtle p-1.5"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {error && (
              <div className="mt-3 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-xs text-spr-error">
                {error}
              </div>
            )}

            {modalMode === "kyc" && (
              <form onSubmit={handleSaveKyc} className="mt-4 space-y-3">
                <select
                  required
                  value={kUnitId}
                  onChange={(e) => setKUnitId(e.target.value)}
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                >
                  {board.unit_ledger.map((u) => (
                    <option key={u.unit_id} value={String(u.unit_id)}>
                      Unit {u.unit_number} · {u.floor_name}
                    </option>
                  ))}
                </select>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <input
                    type="text"
                    required
                    value={kName}
                    onChange={(e) => setKName(e.target.value)}
                    placeholder="Primary Buyer Full Name *"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="tel"
                    inputMode="numeric"
                    maxLength={14}
                    required
                    value={kPhone}
                    onChange={(e) =>
                      setKPhone(sanitizeIndianMobileInput(e.target.value))
                    }
                    placeholder="10-digit Mobile Number *"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-3">
                  <input
                    type="email"
                    value={kEmail}
                    onChange={(e) => setKEmail(e.target.value)}
                    placeholder="Email"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="text"
                    maxLength={10}
                    value={kPan}
                    onChange={(e) => setKPan(e.target.value.toUpperCase())}
                    placeholder="PAN (e.g. ABCDE1234F)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm uppercase"
                  />
                  <input
                    type="text"
                    maxLength={14}
                    value={kAadhaar}
                    onChange={(e) => setKAadhaar(e.target.value)}
                    placeholder="Aadhaar Last-4 (e.g. 4321)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
                <textarea
                  rows={2}
                  value={kAddress}
                  onChange={(e) => setKAddress(e.target.value)}
                  placeholder="Residential Address"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-3">
                  <input
                    type="text"
                    value={kCoName}
                    onChange={(e) => setKCoName(e.target.value)}
                    placeholder="Co-Applicant Name"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="tel"
                    inputMode="numeric"
                    maxLength={14}
                    value={kCoPhone}
                    onChange={(e) =>
                      setKCoPhone(sanitizeIndianMobileInput(e.target.value))
                    }
                    placeholder="Co-App 10-digit Phone"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="text"
                    maxLength={10}
                    value={kCoPan}
                    onChange={(e) => setKCoPan(e.target.value.toUpperCase())}
                    placeholder="Co-App PAN"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm uppercase"
                  />
                </div>
                <input
                  type="text"
                  value={kNotes}
                  onChange={(e) => setKNotes(e.target.value)}
                  placeholder="KYC remarks (optional)"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  Save Buyer KYC
                </button>
              </form>
            )}

            {modalMode === "payment" && (
              <form onSubmit={handleSavePayment} className="mt-4 space-y-3">
                <select
                  required
                  value={pUnitId}
                  onChange={(e) => {
                    setPUnitId(e.target.value);
                    setPDemandId("");
                  }}
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                >
                  {board.unit_ledger.map((u) => (
                    <option key={u.unit_id} value={String(u.unit_id)}>
                      Unit {u.unit_number} · {u.buyer_name} (Bal{" "}
                      {formatInr(u.balance_due)})
                    </option>
                  ))}
                </select>

                <select
                  value={pDemandId}
                  onChange={(e) => {
                    const idStr = e.target.value;
                    setPDemandId(idStr);
                    const matched = openDemandsForPayUnit.find(
                      (d) => String(d.id) === idStr
                    );
                    if (matched) setPAmount(String(matched.balance_remaining));
                  }}
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                >
                  <option value="">On-Account / General Booking Payment</option>
                  {openDemandsForPayUnit.map((d) => (
                    <option key={d.id} value={String(d.id)}>
                      {d.demand_number} · {d.milestone_label} (Bal{" "}
                      {formatInr(d.balance_remaining)})
                    </option>
                  ))}
                </select>

                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <input
                    type="date"
                    required
                    value={pDate}
                    onChange={(e) => setPDate(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="number"
                    min={1}
                    step="0.01"
                    required
                    value={pAmount}
                    onChange={(e) => setPAmount(e.target.value)}
                    onWheel={(e) => e.currentTarget.blur()}
                    placeholder="Amount Received ₹ *"
                    className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>

                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-3">
                  <div className="space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <label className="block text-[11px] font-medium text-spr-text-secondary">
                        Payment Mode *
                      </label>
                      <ManageMasterLink tab="payment_mode" isOwner={isOwner} />
                    </div>
                    <select
                      value={pMode}
                      onChange={(e) =>
                        setPMode(e.target.value as ContractorPaymentMode)
                      }
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    >
                      {effectivePaymentModes.map((opt) => (
                        <option key={opt.code} value={opt.code}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Cheque # / UTR
                    </label>
                    <input
                      type="text"
                      value={pRef}
                      onChange={(e) => setPRef(e.target.value)}
                      placeholder="Cheque # / UTR"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Bank Name
                    </label>
                    <input
                      type="text"
                      value={pBank}
                      onChange={(e) => setPBank(e.target.value)}
                      placeholder="Bank Name"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <input
                  type="text"
                  value={pNotes}
                  onChange={(e) => setPNotes(e.target.value)}
                  placeholder="Receipt remarks (optional)"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />

                <label className="flex items-center gap-2 text-xs text-spr-text-secondary">
                  <input
                    type="checkbox"
                    checked={pOverrideCap}
                    onChange={(e) => setPOverrideCap(e.target.checked)}
                  />
                  Allow payment above Cost Sheet balance (explicit adjustment)
                </label>

                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  Record Payment & Issue Receipt
                </button>
              </form>
            )}
          </div>
        </div>
      )}
      {notifyPreset ? (
        <SendNotificationModal
          preset={notifyPreset}
          onClose={() => setNotifyPreset(null)}
        />
      ) : null}
    </div>
  );
}

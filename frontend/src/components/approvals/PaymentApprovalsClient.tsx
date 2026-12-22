"use client";

import React, { useMemo, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  Banknote,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Filter,
  Loader2,
  Lock,
  Search,
  ShieldCheck,
  X,
} from "lucide-react";
import { KpiCard } from "@/components/ui/KpiCard";
import { ManageMasterLink } from "@/components/ui/ManageMasterLink";
import { UnderlineTabs } from "@/components/ui/UnderlineTabs";
import {
  batchApproveBills,
  batchPayBills,
  fetchPaymentApprovals,
} from "@/controllers/approvalController";
import {
  approveContractorBill,
  rejectContractorBill,
} from "@/controllers/contractorController";
import { optionsByCategory } from "@/controllers/masterController";
import {
  approveVendorBill,
  rejectVendorBill,
} from "@/controllers/vendorController";
import {
  ApprovalBillItem,
  ApprovalBillKind,
  ApprovalQueueBoard,
  MasterOption,
  UserRole,
} from "@/models/models";
import { ApiError } from "@/utils/api";

type ApprovalsTab = "pending" | "ready_to_pay" | "history";
type KindFilter = "all" | ApprovalBillKind;

const FALLBACK_MODES = [
  { code: "cheque", label: "Cheque" },
  { code: "neft_rtgs", label: "NEFT / RTGS" },
  { code: "upi", label: "UPI" },
  { code: "cash", label: "Cash" },
];

const STATUS_BADGE: Record<string, { label: string; className: string }> = {
  pending_approval: {
    label: "Pending Approval",
    className: "bg-spr-warning/15 text-spr-warning",
  },
  approved: {
    label: "Approved",
    className: "bg-spr-info/15 text-spr-info",
  },
  partially_paid: {
    label: "Partially Paid",
    className: "bg-spr-warning/15 text-spr-warning",
  },
  paid: {
    label: "Paid",
    className: "bg-spr-success/15 text-spr-success",
  },
  rejected: {
    label: "Rejected",
    className: "bg-spr-error/15 text-spr-error",
  },
};

function formatInr(amount: number): string {
  return `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

export function PaymentApprovalsClient({
  initialBoard,
  masterOptions = [],
  userRole,
}: {
  initialBoard: ApprovalQueueBoard;
  masterOptions?: MasterOption[];
  userRole: UserRole;
}) {
  const isOwner = userRole === "owner";
  const paymentModeOptions = useMemo(() => {
    const dbOpts = optionsByCategory(masterOptions, "payment_mode");
    const list =
      dbOpts.length > 0
        ? dbOpts.map((o) => ({ code: o.code, label: o.label }))
        : FALLBACK_MODES;
    // Place Cheque first for consolidated cheque payout UX when present
    const chequeFirst = [...list].sort((a, b) =>
      a.code === "cheque" ? -1 : b.code === "cheque" ? 1 : 0
    );
    return chequeFirst;
  }, [masterOptions]);

  const [board, setBoard] = useState<ApprovalQueueBoard>(initialBoard);
  const [selectedProjectIds, setSelectedProjectIds] = useState<number[]>(
    initialBoard.selected_project_ids
  );
  const [activeTab, setActiveTab] = useState<ApprovalsTab>("pending");
  const [kindFilter, setKindFilter] = useState<KindFilter>("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [blockedWarnings, setBlockedWarnings] = useState<
    { bill_number: string; detail: string }[]
  >([]);

  // Pending tab checkboxes (key = "contractor:12" or "vendor:5")
  const [selectedPendingKeys, setSelectedPendingKeys] = useState<string[]>([]);

  // Ready to Pay tab checkboxes scoped by party key ("contractor:vId" or "vendor:vId")
  const [selectedPayBillIdsByParty, setSelectedPayBillIdsByParty] = useState<
    Record<string, number[]>
  >({});

  // Consolidated Cheque / Payout modal
  const [payModalParty, setPayModalParty] = useState<{
    partyKey: string;
    bill_kind: ApprovalBillKind;
    vendor_id: number;
    vendor_name: string;
    bills: ApprovalBillItem[];
  } | null>(null);
  const [pDate, setPDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [pMode, setPMode] = useState<string>(
    paymentModeOptions[0]?.code ?? "cheque"
  );
  const [pRef, setPRef] = useState("");
  const [pAmount, setPAmount] = useState("");
  const [pNotes, setPNotes] = useState("");
  const [modalError, setModalError] = useState<string | null>(null);

  const reloadQueue = async (projIds: number[]) => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const next = await fetchPaymentApprovals(projIds);
      setBoard(next);
      setSelectedPendingKeys([]);
      setSelectedPayBillIdsByParty({});
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError
          ? err.message
          : "Unable to load payment approvals queue."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleToggleProject = async (projectId: number) => {
    const exists = selectedProjectIds.includes(projectId);
    let nextIds: number[];
    if (exists) {
      // Keep at least one project selected; clicking the last one restores all
      if (selectedProjectIds.length === 1) {
        nextIds = board.accessible_projects.map((p) => p.id);
      } else {
        nextIds = selectedProjectIds.filter((id) => id !== projectId);
      }
    } else {
      nextIds = [...selectedProjectIds, projectId];
    }
    setSelectedProjectIds(nextIds);
    await reloadQueue(nextIds);
  };

  const handleSelectAllProjects = async () => {
    const allIds = board.accessible_projects.map((p) => p.id);
    setSelectedProjectIds(allIds);
    await reloadQueue(allIds);
  };

  const matchesSearchAndKind = (item: ApprovalBillItem) => {
    if (kindFilter !== "all" && item.bill_kind !== kindFilter) return false;
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return (
      item.bill_number.toLowerCase().includes(q) ||
      item.vendor_name.toLowerCase().includes(q) ||
      item.project_code.toLowerCase().includes(q) ||
      item.reference_label.toLowerCase().includes(q)
    );
  };

  const pendingItems = useMemo(
    () =>
      board.items.filter(
        (i) => i.status === "pending_approval" && matchesSearchAndKind(i)
      ),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [board.items, kindFilter, searchQuery]
  );

  const readyItems = useMemo(
    () =>
      board.items.filter(
        (i) =>
          (i.status === "approved" || i.status === "partially_paid") &&
          i.balance_remaining > 0 &&
          matchesSearchAndKind(i)
      ),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [board.items, kindFilter, searchQuery]
  );

  const historyItems = useMemo(
    () =>
      board.items.filter(
        (i) =>
          (i.status === "paid" || i.status === "rejected") &&
          matchesSearchAndKind(i)
      ),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [board.items, kindFilter, searchQuery]
  );

  const readyGroupedByParty = useMemo(() => {
    const map = new Map<
      string,
      {
        partyKey: string;
        bill_kind: ApprovalBillKind;
        vendor_id: number;
        vendor_name: string;
        totalRemaining: number;
        overdueCount: number;
        bills: ApprovalBillItem[];
      }
    >();
    for (const item of readyItems) {
      const partyKey = `${item.bill_kind}:${item.vendor_id}`;
      const existing = map.get(partyKey);
      if (existing) {
        existing.bills.push(item);
        existing.totalRemaining =
          Math.round((existing.totalRemaining + item.balance_remaining) * 100) /
          100;
        if (item.is_overdue) existing.overdueCount += 1;
      } else {
        map.set(partyKey, {
          partyKey,
          bill_kind: item.bill_kind,
          vendor_id: item.vendor_id,
          vendor_name: item.vendor_name,
          totalRemaining: item.balance_remaining,
          overdueCount: item.is_overdue ? 1 : 0,
          bills: [item],
        });
      }
    }
    return Array.from(map.values()).sort(
      (a, b) => b.totalRemaining - a.totalRemaining
    );
  }, [readyItems]);

  const togglePendingKey = (key: string) => {
    setSelectedPendingKeys((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    );
  };

  const toggleAllPending = () => {
    const visibleKeys = pendingItems.map((i) => i.key);
    const allChecked =
      visibleKeys.length > 0 &&
      visibleKeys.every((k) => selectedPendingKeys.includes(k));
    setSelectedPendingKeys(allChecked ? [] : visibleKeys);
  };

  const selectedPendingTotal = useMemo(() => {
    const keySet = new Set(selectedPendingKeys);
    return board.items
      .filter((i) => keySet.has(i.key))
      .reduce((sum, i) => sum + i.net_payable, 0);
  }, [board.items, selectedPendingKeys]);

  const handleBatchApprove = async () => {
    if (selectedPendingKeys.length === 0) return;
    setBusy(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    setBlockedWarnings([]);
    try {
      const keySet = new Set(selectedPendingKeys);
      const refs = board.items
        .filter((i) => keySet.has(i.key))
        .map((i) => ({ bill_kind: i.bill_kind, bill_id: i.bill_id }));
      const res = await batchApproveBills(refs);
      await reloadQueue(selectedProjectIds);
      if (res.approved_count > 0) {
        setSuccessMsg(
          `Approved ${res.approved_count} bill${res.approved_count === 1 ? "" : "s"} across selected projects.`
        );
      }
      if (res.blocked.length > 0) {
        setBlockedWarnings(
          res.blocked.map((b) => ({
            bill_number: b.bill_number,
            detail: b.detail,
          }))
        );
      }
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError
          ? err.message
          : "Unable to complete batch approval."
      );
    } finally {
      setBusy(false);
    }
  };

  const handleSingleApprove = async (item: ApprovalBillItem) => {
    setBusy(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    setBlockedWarnings([]);
    try {
      if (item.bill_kind === "contractor") {
        await approveContractorBill(item.bill_id);
      } else {
        await approveVendorBill(item.bill_id);
      }
      await reloadQueue(selectedProjectIds);
      setSuccessMsg(`Approved ${item.bill_number} (${item.vendor_name}).`);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError
          ? err.message
          : `Unable to approve ${item.bill_number}.`
      );
    } finally {
      setBusy(false);
    }
  };

  const handleSingleReject = async (item: ApprovalBillItem) => {
    setBusy(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    setBlockedWarnings([]);
    try {
      if (item.bill_kind === "contractor") {
        await rejectContractorBill(item.bill_id);
      } else {
        await rejectVendorBill(item.bill_id);
      }
      await reloadQueue(selectedProjectIds);
      setSuccessMsg(`Rejected ${item.bill_number}.`);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError
          ? err.message
          : `Unable to reject ${item.bill_number}.`
      );
    } finally {
      setBusy(false);
    }
  };

  const togglePartyBill = (partyKey: string, billId: number) => {
    setSelectedPayBillIdsByParty((prev) => {
      const current = prev[partyKey] ?? [];
      const next = current.includes(billId)
        ? current.filter((id) => id !== billId)
        : [...current, billId];
      return { ...prev, [partyKey]: next };
    });
  };

  const toggleAllPartyBills = (partyKey: string, allIds: number[]) => {
    setSelectedPayBillIdsByParty((prev) => {
      const current = prev[partyKey] ?? [];
      const allSelected =
        allIds.length > 0 && allIds.every((id) => current.includes(id));
      return { ...prev, [partyKey]: allSelected ? [] : allIds };
    });
  };

  const openConsolidatedPayModal = (
    party: (typeof readyGroupedByParty)[number],
    forceAll = false
  ) => {
    const pickedIds = forceAll
      ? party.bills.map((b) => b.bill_id)
      : selectedPayBillIdsByParty[party.partyKey]?.length
        ? selectedPayBillIdsByParty[party.partyKey]
        : party.bills.map((b) => b.bill_id);

    const chosenBills = party.bills.filter((b) => pickedIds.includes(b.bill_id));
    if (chosenBills.length === 0) return;

    const totalSum =
      Math.round(
        chosenBills.reduce((s, b) => s + b.balance_remaining, 0) * 100
      ) / 100;

    setPayModalParty({
      partyKey: party.partyKey,
      bill_kind: party.bill_kind,
      vendor_id: party.vendor_id,
      vendor_name: party.vendor_name,
      bills: chosenBills,
    });
    setPAmount(String(totalSum));
    setPRef("");
    setPNotes("");
    setPMode(paymentModeOptions[0]?.code ?? "cheque");
    setModalError(null);
  };

  const handleConfirmBatchPay = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!payModalParty) return;
    const amt = Number(pAmount);
    const maxTotal =
      Math.round(
        payModalParty.bills.reduce((s, b) => s + b.balance_remaining, 0) * 100
      ) / 100;
    if (!amt || amt <= 0) {
      setModalError("Enter a valid consolidated payment amount greater than 0.");
      return;
    }
    if (amt > maxTotal) {
      setModalError(
        `Amount ${formatInr(amt)} exceeds selected combined balance ${formatInr(maxTotal)}.`
      );
      return;
    }
    if ((pMode === "cheque" || pMode === "neft_rtgs") && !pRef.trim()) {
      setModalError("Enter Cheque # or UTR reference number.");
      return;
    }

    setBusy(true);
    setModalError(null);
    setSuccessMsg(null);
    try {
      const res = await batchPayBills({
        bill_kind: payModalParty.bill_kind,
        vendor_id: payModalParty.vendor_id,
        bill_ids: payModalParty.bills.map((b) => b.bill_id),
        payment_date: pDate,
        payment_mode: pMode,
        reference_number: pRef.trim() || null,
        total_amount: amt,
        notes: pNotes.trim() || null,
      });
      setPayModalParty(null);
      await reloadQueue(selectedProjectIds);
      setSuccessMsg(
        `Paid ${formatInr(res.total_paid)} to ${res.vendor_name} across ${res.bills_paid_count} bill${res.bills_paid_count === 1 ? "" : "s"}${res.reference_number ? ` (Ref: ${res.reference_number})` : ""} — ${res.payment_numbers.join(", ")}.`
      );
    } catch (err) {
      setModalError(
        err instanceof ApiError
          ? err.message
          : "Failed to record consolidated payout."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-semibold">Payment Approvals</h1>
          <p className="text-sm text-spr-text-secondary">
            Review and batch-approve Contractor and Material Supplier bills
            across projects, or issue one consolidated cheque / UTR per party.
          </p>
        </div>
      </div>

      {errorMsg && (
        <div className="flex items-start gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {successMsg && (
        <div className="flex items-start gap-2 rounded-xl border border-spr-success/30 bg-spr-success/10 p-3 text-sm text-spr-success">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {blockedWarnings.length > 0 && (
        <div className="rounded-xl border border-spr-warning/40 bg-spr-warning/10 p-3 text-xs text-spr-warning">
          <div className="flex items-center gap-1.5 font-semibold">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>
              {blockedWarnings.length} bill
              {blockedWarnings.length === 1 ? "" : "s"} stayed pending due to
              verification gates:
            </span>
          </div>
          <ul className="mt-1.5 list-disc space-y-0.5 pl-5">
            {blockedWarnings.map((w) => (
              <li key={w.bill_number}>
                <span className="font-mono font-semibold">{w.bill_number}</span>:{" "}
                {w.detail}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* KPI Strip */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          variant={board.pending_count > 0 ? "tint-warning" : "tint-success"}
          size="sm"
          label="Pending Approval"
          value={board.pending_count}
          subtitle={`${formatInr(board.pending_amount)} awaiting sign-off`}
          icon={<Clock className="h-4 w-4" />}
        />
        <KpiCard
          variant="solid-terracotta"
          size="sm"
          label="Approved & Ready to Pay"
          value={formatInr(board.ready_to_pay_amount)}
          subtitle={`${board.ready_to_pay_count} due bill${board.ready_to_pay_count === 1 ? "" : "s"}`}
          icon={<Banknote className="h-4 w-4" />}
        />
        <KpiCard
          variant="tint-indigo"
          size="sm"
          label="Pending Mix"
          value={`${board.pending_contractor_count} C · ${board.pending_vendor_count} S`}
          subtitle="Contractors vs. Material Suppliers"
          icon={<ClipboardCheck className="h-4 w-4" />}
        />
        <KpiCard
          variant={board.overdue_count > 0 ? "tint-warning" : "tint-success"}
          size="sm"
          label="Overdue Supplier Bills"
          value={formatInr(board.overdue_amount)}
          subtitle={`${board.overdue_count} past due date`}
          icon={<AlertTriangle className="h-4 w-4" />}
        />
      </div>

      {/* Multi-Project Selector / Checker */}
      <section className="rounded-2xl border border-spr-border bg-spr-surface p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-spr-text-secondary">
            <Filter className="h-3.5 w-3.5 text-spr-accent" />
            <span>
              Project Selector ({selectedProjectIds.length}/
              {board.accessible_projects.length} selected)
            </span>
          </div>
          {board.accessible_projects.length > 1 && (
            <button
              type="button"
              disabled={loading}
              onClick={() => void handleSelectAllProjects()}
              className="rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-xs font-medium text-spr-text-secondary hover:bg-spr-elevated hover:text-spr-text-primary disabled:opacity-50"
            >
              All Projects ({board.accessible_projects.length})
            </button>
          )}
        </div>

        {board.accessible_projects.length === 0 ? (
          <p className="mt-2 text-xs text-spr-text-muted">
            No projects assigned to your account yet.
          </p>
        ) : (
          <div className="mt-3 flex flex-wrap gap-2">
            {board.accessible_projects.map((proj) => {
              const checked = selectedProjectIds.includes(proj.id);
              return (
                <label
                  key={proj.id}
                  className={`inline-flex cursor-pointer items-center gap-2 rounded-xl border px-3 py-1.5 text-xs transition ${
                    checked
                      ? "border-spr-accent bg-spr-accent/10 font-semibold text-spr-text-primary"
                      : "border-spr-border bg-spr-subtle text-spr-text-secondary hover:bg-spr-elevated"
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    disabled={loading}
                    onChange={() => void handleToggleProject(proj.id)}
                    className="h-3.5 w-3.5 accent-spr-accent"
                  />
                  <span className="font-mono text-[11px]">{proj.code}</span>
                  <span>{proj.name}</span>
                </label>
              );
            })}
          </div>
        )}
      </section>

      {/* Tabs + Party Filter + Search */}
      <UnderlineTabs<ApprovalsTab>
        activeId={activeTab}
        onChange={setActiveTab}
        tabs={[
          {
            id: "pending",
            label: "Pending Approval",
            count: pendingItems.length,
          },
          {
            id: "ready_to_pay",
            label: "Ready to Pay (Consolidated Payout)",
            count: readyItems.length,
          },
          {
            id: "history",
            label: "Paid & Rejected",
            count: historyItems.length,
          },
        ]}
      />

      <div className="flex flex-col gap-3 rounded-2xl border border-spr-border bg-spr-surface p-4 sm:flex-row sm:items-center sm:justify-between">
        <div
          role="group"
          aria-label="Filter by party type"
          className="inline-flex max-w-full flex-wrap items-center gap-1 rounded-xl border border-spr-border/70 bg-spr-subtle p-1"
        >
          {(
            [
              ["all", "All Parties"],
              ["contractor", "Contractors"],
              ["vendor", "Material Suppliers"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              aria-pressed={kindFilter === id}
              onClick={() => setKindFilter(id)}
              className={`rounded-lg px-3 py-1.5 text-xs transition ${
                kindFilter === id
                  ? "bg-spr-surface font-semibold text-spr-text-primary shadow-xs"
                  : "font-medium text-spr-text-secondary hover:text-spr-text-primary"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-spr-text-muted" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search bill #, party, or project..."
            className="w-full rounded-xl border border-spr-border bg-spr-page py-1.5 pl-9 pr-3 text-sm text-spr-text-primary focus:border-spr-accent focus:outline-none sm:w-64"
          />
        </div>
      </div>

      {loading ? (
        <div className="flex items-center gap-2 rounded-2xl border border-spr-border bg-spr-surface p-8 text-sm text-spr-text-muted">
          <Loader2 className="h-4 w-4 animate-spin" />
          <span>Refreshing approvals across selected projects...</span>
        </div>
      ) : activeTab === "pending" ? (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-spr-border pb-3">
            <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-spr-text-primary">
              <input
                type="checkbox"
                checked={
                  pendingItems.length > 0 &&
                  pendingItems.every((i) => selectedPendingKeys.includes(i.key))
                }
                onChange={toggleAllPending}
                disabled={pendingItems.length === 0}
                className="h-4 w-4 accent-spr-accent"
              />
              <span>Select All Pending ({pendingItems.length})</span>
            </label>

            <div className="flex flex-wrap items-center gap-3">
              {selectedPendingKeys.length > 0 && (
                <span className="text-xs font-medium text-spr-text-secondary tabular-nums">
                  {selectedPendingKeys.length} selected ·{" "}
                  <strong className="text-spr-text-primary">
                    {formatInr(selectedPendingTotal)}
                  </strong>
                </span>
              )}
              <button
                type="button"
                disabled={busy || selectedPendingKeys.length === 0}
                onClick={() => void handleBatchApprove()}
                className="inline-flex items-center gap-1.5 rounded-xl bg-spr-success px-4 py-2 text-xs font-semibold text-spr-text-inverse shadow-xs transition hover:opacity-95 disabled:opacity-50"
              >
                {busy ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <CheckCircle2 className="h-3.5 w-3.5" />
                )}
                Approve Selected ({selectedPendingKeys.length})
              </button>
            </div>
          </div>

          {pendingItems.length === 0 ? (
            <p className="py-6 text-center text-sm text-spr-text-muted">
              No bills waiting for approval in the selected projects.
            </p>
          ) : (
            <div className="space-y-3">
              {pendingItems.map((item) => {
                const checked = selectedPendingKeys.includes(item.key);
                return (
                  <div
                    key={item.key}
                    className={`flex flex-wrap items-center justify-between gap-4 rounded-xl border p-4 transition ${
                      checked
                        ? "border-spr-accent bg-spr-accent/5"
                        : "border-spr-border bg-spr-subtle"
                    }`}
                  >
                    <div className="flex min-w-0 flex-1 items-start gap-3">
                      <input
                        type="checkbox"
                        aria-label={`Select ${item.bill_number}`}
                        checked={checked}
                        onChange={() => togglePendingKey(item.key)}
                        className="mt-1 h-4 w-4 shrink-0 accent-spr-accent"
                      />
                      <div className="min-w-0 space-y-1.5">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded bg-spr-surface px-2 py-0.5 font-mono text-[11px] font-semibold text-spr-accent">
                            {item.project_code}
                          </span>
                          <span className="font-mono text-xs font-bold text-spr-text-primary">
                            {item.bill_number}
                          </span>
                          <span
                            className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                              item.bill_kind === "contractor"
                                ? "bg-spr-info/15 text-spr-info"
                                : "bg-spr-warning/15 text-spr-warning"
                            }`}
                          >
                            {item.bill_kind === "contractor"
                              ? "Contractor"
                              : "Supplier"}
                          </span>
                          <span className="font-mono text-[11px] text-spr-text-muted">
                            {item.bill_date}
                          </span>
                        </div>

                        <p className="text-sm font-semibold">
                          {item.vendor_name} ·{" "}
                          <span className="font-mono text-xs font-normal text-spr-text-secondary">
                            {item.reference_label}
                          </span>
                        </p>

                        {item.gate_summary && (
                          <span
                            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${
                              item.gate_passed
                                ? "bg-spr-success/15 text-spr-success"
                                : "bg-spr-warning/15 text-spr-warning"
                            }`}
                          >
                            {item.gate_passed ? (
                              <ShieldCheck className="h-3.5 w-3.5" />
                            ) : (
                              <Lock className="h-3.5 w-3.5" />
                            )}
                            {item.gate_summary}
                          </span>
                        )}

                        <p className="text-xs text-spr-text-muted tabular-nums">
                          Gross {formatInr(item.gross_amount)} · Deductions{" "}
                          {formatInr(item.deductions_amount)} ·{" "}
                          <strong className="text-spr-text-primary">
                            Net {formatInr(item.net_payable)}
                          </strong>
                        </p>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void handleSingleApprove(item)}
                        className="inline-flex items-center gap-1 rounded-xl bg-spr-success px-3 py-1.5 text-xs font-medium text-spr-text-inverse disabled:opacity-50"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Approve
                      </button>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void handleSingleReject(item)}
                        className="rounded-xl border border-spr-error/40 bg-spr-error/10 px-3 py-1.5 text-xs font-medium text-spr-error disabled:opacity-50"
                      >
                        Reject
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      ) : activeTab === "ready_to_pay" ? (
        <section className="space-y-4">
          {readyGroupedByParty.length === 0 ? (
            <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center text-sm text-spr-text-muted">
              No approved unpaid bills in the selected projects.
            </div>
          ) : (
            readyGroupedByParty.map((party) => {
              const selectedIds = selectedPayBillIdsByParty[party.partyKey] ?? [];
              const selectedBills = party.bills.filter((b) =>
                selectedIds.includes(b.bill_id)
              );
              const selectedSum = selectedBills.reduce(
                (s, b) => s + b.balance_remaining,
                0
              );
              const allIds = party.bills.map((b) => b.bill_id);
              const allChecked =
                allIds.length > 0 && allIds.every((id) => selectedIds.includes(id));

              return (
                <article
                  key={party.partyKey}
                  className="overflow-hidden rounded-2xl border border-spr-border bg-spr-surface"
                >
                  <div className="flex flex-col gap-3 bg-spr-subtle/70 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <h2 className="text-sm font-bold text-spr-text-primary">
                          {party.vendor_name}
                        </h2>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${
                            party.bill_kind === "contractor"
                              ? "bg-spr-info/15 text-spr-info"
                              : "bg-spr-warning/15 text-spr-warning"
                          }`}
                        >
                          {party.bill_kind === "contractor"
                            ? "Contractor"
                            : "Material Supplier"}
                        </span>
                        <span className="rounded-full bg-spr-surface px-2 py-0.5 text-[11px] font-medium text-spr-text-secondary">
                          {party.bills.length} due bill
                          {party.bills.length === 1 ? "" : "s"}
                        </span>
                        {party.overdueCount > 0 && (
                          <span className="rounded-full bg-spr-error/15 px-2 py-0.5 text-[11px] font-semibold text-spr-error">
                            {party.overdueCount} overdue
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-spr-text-secondary tabular-nums">
                        Combined Outstanding:{" "}
                        <strong className="font-mono text-spr-accent">
                          {formatInr(party.totalRemaining)}
                        </strong>
                        {selectedBills.length > 0 && (
                          <span className="ml-2 text-spr-text-primary">
                            · {selectedBills.length} selected (
                            {formatInr(selectedSum)})
                          </span>
                        )}
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2.5">
                      <label className="inline-flex cursor-pointer items-center gap-1.5 text-xs font-medium text-spr-text-secondary">
                        <input
                          type="checkbox"
                          checked={allChecked}
                          onChange={() =>
                            toggleAllPartyBills(party.partyKey, allIds)
                          }
                          className="h-3.5 w-3.5 accent-spr-accent"
                        />
                        <span>Select All Due</span>
                      </label>
                      <button
                        type="button"
                        onClick={() => openConsolidatedPayModal(party)}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-3.5 py-2 text-xs font-semibold text-spr-text-inverse shadow-xs transition hover:bg-spr-accent-hover"
                      >
                        <Banknote className="h-3.5 w-3.5" />
                        {selectedBills.length > 0
                          ? `Pay Selected (${selectedBills.length} · ${formatInr(selectedSum)})`
                          : `Create Cheque / Payout (${formatInr(party.totalRemaining)})`}
                      </button>
                    </div>
                  </div>

                  <div className="divide-y divide-spr-border/70 px-5 py-2">
                    {party.bills.map((bill) => {
                      const isChecked = selectedIds.includes(bill.bill_id);
                      const badge = STATUS_BADGE[bill.status] ?? {
                        label: bill.status,
                        className: "bg-spr-subtle text-spr-text-secondary",
                      };
                      return (
                        <label
                          key={bill.key}
                          className="flex cursor-pointer flex-wrap items-center justify-between gap-3 py-3"
                        >
                          <div className="flex items-start gap-3">
                            <input
                              type="checkbox"
                              checked={isChecked}
                              onChange={() =>
                                togglePartyBill(party.partyKey, bill.bill_id)
                              }
                              className="mt-1 h-4 w-4 shrink-0 accent-spr-accent"
                            />
                            <div className="space-y-1">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="rounded bg-spr-subtle px-2 py-0.5 font-mono text-[11px] font-semibold text-spr-accent">
                                  {bill.project_code}
                                </span>
                                <span className="font-mono text-xs font-bold">
                                  {bill.bill_number}
                                </span>
                                <span
                                  className={`rounded-full px-2 py-0.5 text-[11px] font-medium ${badge.className}`}
                                >
                                  {badge.label}
                                </span>
                                {bill.is_overdue && (
                                  <span className="rounded-full bg-spr-error/15 px-2 py-0.5 text-[11px] font-semibold text-spr-error">
                                    Overdue (Due {bill.due_date})
                                  </span>
                                )}
                              </div>
                              <p className="text-xs text-spr-text-secondary">
                                {bill.reference_label} · Bill Date{" "}
                                {bill.bill_date}
                              </p>
                            </div>
                          </div>

                          <div className="text-right font-mono text-xs tabular-nums">
                            <p className="font-bold text-spr-text-primary">
                              Due: {formatInr(bill.balance_remaining)}
                            </p>
                            <p className="text-[11px] text-spr-text-muted">
                              Net {formatInr(bill.net_payable)} · Paid{" "}
                              {formatInr(bill.amount_paid)}
                            </p>
                          </div>
                        </label>
                      );
                    })}
                  </div>
                </article>
              );
            })
          )}
        </section>
      ) : (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          {historyItems.length === 0 ? (
            <p className="py-6 text-center text-sm text-spr-text-muted">
              No settled or rejected bills in the selected projects.
            </p>
          ) : (
            <div className="space-y-2.5">
              {historyItems.map((item) => {
                const badge = STATUS_BADGE[item.status] ?? {
                  label: item.status,
                  className: "bg-spr-subtle text-spr-text-secondary",
                };
                return (
                  <div
                    key={item.key}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-spr-border bg-spr-subtle p-3.5"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded bg-spr-surface px-2 py-0.5 font-mono text-[11px] font-semibold text-spr-accent">
                          {item.project_code}
                        </span>
                        <span className="font-mono text-xs font-bold">
                          {item.bill_number}
                        </span>
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${badge.className}`}
                        >
                          {badge.label}
                        </span>
                      </div>
                      <p className="text-xs font-semibold">
                        {item.vendor_name} ·{" "}
                        <span className="font-mono font-normal text-spr-text-secondary">
                          {item.reference_label}
                        </span>
                      </p>
                    </div>
                    <div className="text-right font-mono text-xs tabular-nums">
                      <p className="font-bold">{formatInr(item.net_payable)}</p>
                      <p className="text-[11px] text-spr-text-muted">
                        Paid {formatInr(item.amount_paid)}
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}

      {/* Consolidated Cheque / Payout Modal */}
      {payModalParty && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="consolidated-pay-modal-title"
          className="fixed inset-0 z-50 flex items-end justify-center bg-spr-inverse/60 p-0 sm:items-center sm:p-4"
        >
          <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-2xl border border-spr-border bg-spr-surface p-6 sm:rounded-2xl">
            <div className="flex items-center justify-between">
              <h2
                id="consolidated-pay-modal-title"
                className="text-lg font-semibold"
              >
                Create Consolidated Cheque / Payout
              </h2>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setPayModalParty(null)}
                className="rounded-lg border border-spr-border bg-spr-subtle p-1.5"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-3 rounded-xl border border-spr-border bg-spr-subtle p-3 text-xs">
              <p className="font-semibold text-spr-text-primary">
                {payModalParty.vendor_name} (
                {payModalParty.bill_kind === "contractor"
                  ? "Contractor"
                  : "Material Supplier"}
                )
              </p>
              <p className="mt-1 text-spr-text-secondary">
                Settling {payModalParty.bills.length} bill
                {payModalParty.bills.length === 1 ? "" : "s"}:{" "}
                <span className="font-mono">
                  {payModalParty.bills
                    .map((b) => `${b.bill_number} (${formatInr(b.balance_remaining)})`)
                    .join(", ")}
                </span>
              </p>
            </div>

            {modalError && (
              <div className="mt-3 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-xs text-spr-error">
                {modalError}
              </div>
            )}

            <form onSubmit={handleConfirmBatchPay} className="mt-4 space-y-3">
              <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                <div className="space-y-1">
                  <label className="block text-[11px] font-medium text-spr-text-secondary">
                    Payment Date *
                  </label>
                  <input
                    type="date"
                    required
                    value={pDate}
                    onChange={(e) => setPDate(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label className="block text-[11px] font-medium text-spr-text-secondary">
                    Total Consolidated Amount ₹ *
                  </label>
                  <input
                    type="number"
                    min={1}
                    step="0.01"
                    required
                    value={pAmount}
                    onChange={(e) => setPAmount(e.target.value)}
                    onWheel={(e) => e.currentTarget.blur()}
                    className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 font-mono text-sm"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                <div className="space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Payment Mode *
                    </label>
                    <ManageMasterLink tab="payment_mode" isOwner={isOwner} />
                  </div>
                  <select
                    value={pMode}
                    onChange={(e) => setPMode(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  >
                    {paymentModeOptions.map((opt) => (
                      <option key={opt.code} value={opt.code}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-1">
                  <label className="block text-[11px] font-medium text-spr-text-secondary">
                    Cheque # / UTR / Ref #
                  </label>
                  <input
                    type="text"
                    value={pRef}
                    onChange={(e) => setPRef(e.target.value)}
                    placeholder="e.g. CHQ-501204 or UTR"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div className="space-y-1">
                <label className="block text-[11px] font-medium text-spr-text-secondary">
                  Notes (optional)
                </label>
                <input
                  type="text"
                  value={pNotes}
                  onChange={(e) => setPNotes(e.target.value)}
                  placeholder="Consolidated payout notes"
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
              </div>

              <button
                type="submit"
                disabled={busy}
                className="w-full rounded-xl bg-spr-accent py-2.5 text-sm font-semibold text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-50"
              >
                {busy
                  ? "Recording Consolidated Payout..."
                  : "Record Consolidated Cheque / Payout"}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

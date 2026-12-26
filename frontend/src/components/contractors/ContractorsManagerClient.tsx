"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  Banknote,
  Briefcase,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  ClipboardList,
  Download,
  Edit3,
  Eye,
  EyeOff,
  IndianRupee,
  Loader2,
  Lock,
  Plus,
  Send,
  ShieldCheck,
  Upload,
  Users,
  X,
} from "lucide-react";
import { useActiveProject } from "@/context/ActiveProjectContext";
import {
  SendNotificationModal,
  SendNotificationPreset,
} from "@/components/notifications/SendNotificationModal";
import { BulkCsvImportModal } from "@/components/ui/BulkCsvImportModal";
import { KpiCard } from "@/components/ui/KpiCard";
import { ManageMasterLink } from "@/components/ui/ManageMasterLink";
import { TermTooltip } from "@/components/ui/TermTooltip";
import { UnderlineTabs } from "@/components/ui/UnderlineTabs";
import {
  downloadBulkCsv,
  downloadPartyLedgerCsv,
  downloadProjectLedgerSummaryCsv,
} from "@/controllers/bulkCsvController";
import { fetchProjectConstructionBoard } from "@/controllers/constructionController";
import {
  approveContractorBill,
  createContractorBill,
  createVendor,
  createWorkOrder,
  fetchProjectContractorBoard,
  fetchVendors,
  recordContractorPayment,
  rejectContractorBill,
  updateVendor,
} from "@/controllers/contractorController";
import { optionLabel, optionsByCategory } from "@/controllers/masterController";
import {
  ContractorBill,
  ContractorBillStatus,
  ContractorBillType,
  ContractorPaymentMode,
  MasterOption,
  ProjectContractorBoard,
  ProjectMilestone,
  ProjectSummary,
  UserRole,
  VendorContractor,
  VendorType,
} from "@/models/models";
import { ApiError } from "@/utils/api";
import {
  sanitizeIndianMobileInput,
  validateIndianMobile,
  validateOptionalEmail,
  validateOptionalGstin,
  validateOptionalIfsc,
  validateOptionalPan,
  validateRequiredText,
} from "@/utils/validators";

const FALLBACK_TRADE_LABELS: Record<string, string> = {
  civil_contractor: "Civil Contractor",
  electrical_contractor: "Electrical Contractor",
  plumbing_contractor: "Plumbing Contractor",
  flooring_contractor: "Flooring Contractor",
  other: "Other",
  material_supplier: "Material Supplier",
};

const BILL_STATUS_BADGE: Record<
  ContractorBillStatus,
  { label: string; className: string }
> = {
  pending_approval: {
    label: "Pending Approval",
    className: "bg-spr-warning/15 text-spr-warning",
  },
  approved: {
    label: "Approved",
    className: "bg-spr-info/15 text-spr-info",
  },
  partially_paid: {
    label: "Partial Paid",
    className: "bg-spr-warning/15 text-spr-warning",
  },
  paid: { label: "Paid", className: "bg-spr-success/15 text-spr-success" },
  rejected: { label: "Rejected", className: "bg-spr-error/15 text-spr-error" },
};

const BILL_TYPE_LABELS: Record<ContractorBillType, string> = {
  milestone_tranche: "Milestone Tranche",
  advance: "Mobilization Advance",
  final_settlement: "Final Settlement",
  retention_release: "Retention Release",
};

const FALLBACK_MODE_LABELS: Record<string, string> = {
  neft_rtgs: "NEFT / RTGS",
  cheque: "Cheque",
  upi: "UPI",
  cash: "Cash",
};

function formatInr(amount: number): string {
  return `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

type ContractorTab = "ledger" | "bills" | "payments" | "directory";

export function ContractorsManagerClient({
  projects,
  initialVendors,
  initialBoard,
  initialMilestones,
  masterOptions = [],
  userRole,
}: {
  projects: ProjectSummary[];
  initialVendors: VendorContractor[];
  initialBoard: ProjectContractorBoard | null;
  initialMilestones: ProjectMilestone[];
  masterOptions?: MasterOption[];
  userRole: UserRole;
}) {
  const tradeOptions = optionsByCategory(masterOptions, "contractor_trade");
  const effectiveTradeOptions =
    tradeOptions.length > 0
      ? tradeOptions.map((o) => ({ code: o.code, label: o.label }))
      : Object.entries(FALLBACK_TRADE_LABELS)
          .filter(([code]) => code !== "material_supplier")
          .map(([code, label]) => ({ code, label }));

  const paymentModeOptions = optionsByCategory(masterOptions, "payment_mode");
  const effectivePaymentModes =
    paymentModeOptions.length > 0
      ? paymentModeOptions.map((o) => ({ code: o.code, label: o.label }))
      : Object.entries(FALLBACK_MODE_LABELS).map(([code, label]) => ({
          code,
          label,
        }));

  const tradeLabel = (code: string) =>
    optionLabel(masterOptions, "contractor_trade", code, FALLBACK_TRADE_LABELS);
  const modeLabel = (code: string) =>
    optionLabel(masterOptions, "payment_mode", code, FALLBACK_MODE_LABELS);
  const { activeProjectId } = useActiveProject();
  const lastProjectIdRef = useRef<number>(initialBoard?.project_id ?? 0);
  const [vendors, setVendors] = useState<VendorContractor[]>(initialVendors);
  const [board, setBoard] = useState<ProjectContractorBoard | null>(
    initialBoard
  );
  const [milestones, setMilestones] =
    useState<ProjectMilestone[]>(initialMilestones);
  const [activeTab, setActiveTab] = useState<ContractorTab>("ledger");
  const [showDeactivated, setShowDeactivated] = useState(false);
  const [importModalKind, setImportModalKind] = useState<
    null | "contractors" | "contractor_bills"
  >(null);
  const [downloadingCsv, setDownloadingCsv] = useState(false);
  const [collapsedWoIds, setCollapsedWoIds] = useState<Record<number, boolean>>(
    {}
  );
  const [loadingBoard, setLoadingBoard] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [modalMode, setModalMode] = useState<
    null | "vendor" | "work_order" | "bill" | "payment"
  >(null);
  const [editingVendor, setEditingVendor] = useState<VendorContractor | null>(
    null
  );
  const [payBill, setPayBill] = useState<ContractorBill | null>(null);

  // Vendor form
  const [vName, setVName] = useState("");
  const [vType, setVType] = useState<VendorType>(
    effectiveTradeOptions[0]?.code ?? "civil_contractor"
  );
  const [vContact, setVContact] = useState("");
  const [vPhone, setVPhone] = useState("");
  const [vEmail, setVEmail] = useState("");
  const [vPan, setVPan] = useState("");
  const [vGst, setVGst] = useState("");
  const [vBankName, setVBankName] = useState("");
  const [vAccountNo, setVAccountNo] = useState("");
  const [vIfsc, setVIfsc] = useState("");
  const [vRate, setVRate] = useState("");
  const [vOpeningBalance, setVOpeningBalance] = useState("0");
  const [vOpeningDate, setVOpeningDate] = useState("");
  const [vOpeningNotes, setVOpeningNotes] = useState("");
  const [vActive, setVActive] = useState(true);

  // Bills date range filter ([T5.21])
  const [billFromDate, setBillFromDate] = useState("");
  const [billToDate, setBillToDate] = useState("");

  // Work Order form
  const [woVendorId, setWoVendorId] = useState(() =>
    String(initialVendors[0]?.id ?? "")
  );
  const [woScope, setWoScope] = useState("");
  const [woAmount, setWoAmount] = useState("500000");
  const [woRetention, setWoRetention] = useState("5");

  // Bill form
  const [bWoId, setBWoId] = useState("");
  const [bType, setBType] = useState<ContractorBillType>("milestone_tranche");
  const [bMilestoneId, setBMilestoneId] = useState("");
  const [bDate, setBDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [bGross, setBGross] = useState("250000");
  const [bAdvanceAdj, setBAdvanceAdj] = useState("0");
  const [bNotes, setBNotes] = useState("");

  // Payment form
  const [pDate, setPDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [pAmount, setPAmount] = useState("");
  const [pMode, setPMode] = useState<ContractorPaymentMode>(
    effectivePaymentModes[0]?.code ?? "neft_rtgs"
  );
  const [pRef, setPRef] = useState("");
  const [notifyPreset, setNotifyPreset] =
    useState<SendNotificationPreset | null>(null);

  const canApproveBills =
    userRole === "owner" || userRole === "project_owner";
  const deactivatedCount = vendors.filter((v) => !v.is_active).length;
  const visibleContractors = showDeactivated
    ? vendors
    : vendors.filter((v) => v.is_active);

  const reloadProject = useCallback(async (projectId: number) => {
    const [nextBoard, cBoard, nextVendors] = await Promise.all([
      fetchProjectContractorBoard(projectId),
      fetchProjectConstructionBoard(projectId),
      fetchVendors(),
    ]);
    setBoard(nextBoard);
    setMilestones(cBoard.milestones);
    setVendors(nextVendors);
  }, [setVendors]);

  const handleSelectProject = useCallback(
    async (projectId: number) => {
      setLoadingBoard(true);
      setError(null);
      try {
        await reloadProject(projectId);
      } catch (err) {
        setError(
          err instanceof ApiError
            ? err.message
            : "Unable to load contractor board."
        );
      } finally {
        setLoadingBoard(false);
      }
    },
    [reloadProject]
  );

  useEffect(() => {
    if (!activeProjectId || activeProjectId === lastProjectIdRef.current) return;
    lastProjectIdRef.current = activeProjectId;
    void handleSelectProject(activeProjectId);
  }, [activeProjectId, handleSelectProject]);

  const openCreateVendorModal = () => {
    setEditingVendor(null);
    setVName("");
    setVType("civil_contractor");
    setVContact("");
    setVPhone("");
    setVEmail("");
    setVPan("");
    setVGst("");
    setVBankName("");
    setVAccountNo("");
    setVIfsc("");
    setVRate("");
    setVOpeningBalance("0");
    setVOpeningDate("");
    setVOpeningNotes("");
    setVActive(true);
    setModalError(null);
    setModalMode("vendor");
  };

  const openEditVendorModal = (v: VendorContractor) => {
    setEditingVendor(v);
    setVName(v.name);
    setVType(v.vendor_type);
    setVContact(v.contact_person ?? "");
    setVPhone(v.phone);
    setVEmail(v.email ?? "");
    setVPan(v.pan_number ?? "");
    setVGst(v.gst_number ?? "");
    setVBankName(v.bank_name ?? "");
    setVAccountNo(v.bank_account_number ?? "");
    setVIfsc(v.bank_ifsc ?? "");
    setVRate(v.agreed_rate_summary ?? "");
    setVOpeningBalance(String(v.opening_balance ?? 0));
    setVOpeningDate(v.opening_balance_date ?? "");
    setVOpeningNotes(v.opening_balance_notes ?? "");
    setVActive(v.is_active);
    setModalError(null);
    setModalMode("vendor");
  };

  const handleToggleVendorActive = async (v: VendorContractor) => {
    setError(null);
    try {
      const updated = await updateVendor(v.id, { is_active: !v.is_active });
      setVendors((prev) => prev.map((row) => (row.id === updated.id ? updated : row)));
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to update contractor status."
      );
    }
  };

  const handleSaveVendor = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingVendor) {
      const nameCheck = validateRequiredText(vName, "Contractor name", 2);
      if (nameCheck.error) {
        setModalError(nameCheck.error);
        return;
      }
    }
    const phoneCheck = validateIndianMobile(vPhone, "Phone");
    if (phoneCheck.error) {
      setModalError(phoneCheck.error);
      return;
    }
    const emailCheck = validateOptionalEmail(vEmail, "Email");
    if (emailCheck.error) {
      setModalError(emailCheck.error);
      return;
    }
    const panCheck = validateOptionalPan(vPan, "PAN");
    if (panCheck.error) {
      setModalError(panCheck.error);
      return;
    }
    const gstCheck = validateOptionalGstin(vGst);
    if (gstCheck.error) {
      setModalError(gstCheck.error);
      return;
    }
    const ifscCheck = validateOptionalIfsc(vIfsc);
    if (ifscCheck.error) {
      setModalError(ifscCheck.error);
      return;
    }

    setSaving(true);
    setModalError(null);
    try {
      if (editingVendor) {
        const updated = await updateVendor(editingVendor.id, {
          contact_person: vContact.trim() || null,
          phone: phoneCheck.value,
          email: emailCheck.value,
          pan_number: panCheck.value,
          gst_number: gstCheck.value,
          bank_name: vBankName.trim() || null,
          bank_account_number: vAccountNo.trim() || null,
          bank_ifsc: ifscCheck.value,
          agreed_rate_summary: vRate.trim() || null,
          opening_balance: Number(vOpeningBalance) || 0,
          opening_balance_date: vOpeningDate || null,
          opening_balance_notes: vOpeningNotes.trim() || null,
          is_active: vActive,
        });
        setVendors((prev) =>
          prev.map((row) => (row.id === updated.id ? updated : row))
        );
        if (board) {
          await reloadProject(board.project_id);
        }
      } else {
        const created = await createVendor({
          name: vName.trim(),
          vendor_type: vType,
          contact_person: vContact.trim() || null,
          phone: phoneCheck.value,
          email: emailCheck.value,
          pan_number: panCheck.value,
          gst_number: gstCheck.value,
          bank_name: vBankName.trim() || null,
          bank_account_number: vAccountNo.trim() || null,
          bank_ifsc: ifscCheck.value,
          agreed_rate_summary: vRate.trim() || null,
          opening_balance: Number(vOpeningBalance) || 0,
          opening_balance_date: vOpeningDate || null,
          opening_balance_notes: vOpeningNotes.trim() || null,
        });
        setVendors((prev) => [...prev, created]);
      }
      setModalMode(null);
      setEditingVendor(null);
      setActiveTab("directory");
    } catch (err) {
      setModalError(
        err instanceof ApiError
          ? err.message
          : editingVendor
            ? "Unable to update contractor."
            : "Unable to add contractor."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleCreateWorkOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board) return;
    setSaving(true);
    setModalError(null);
    try {
      await createWorkOrder(board.project_id, {
        vendor_id: Number(woVendorId),
        scope_description: woScope,
        contract_amount: Number(woAmount),
        retention_percentage: Number(woRetention) || 0,
      });
      await reloadProject(board.project_id);
      setModalMode(null);
      setWoScope("");
      setActiveTab("bills");
    } catch (err) {
      setModalError(
        err instanceof ApiError ? err.message : "Unable to issue work order."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleCreateBill = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board) return;
    setSaving(true);
    setModalError(null);
    try {
      await createContractorBill(board.project_id, {
        work_order_id: Number(bWoId),
        linked_milestone_id: bMilestoneId ? Number(bMilestoneId) : null,
        bill_type: bType,
        bill_date: bDate,
        gross_amount: Number(bGross),
        advance_adjusted: Number(bAdvanceAdj) || 0,
        notes: bNotes || null,
      });
      await reloadProject(board.project_id);
      setModalMode(null);
      setBNotes("");
      setActiveTab("bills");
    } catch (err) {
      setModalError(
        err instanceof ApiError ? err.message : "Unable to draft bill."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleApproveBill = async (billId: number) => {
    if (!board) return;
    setError(null);
    try {
      await approveContractorBill(billId);
      await reloadProject(board.project_id);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Milestone gate blocked approval."
      );
    }
  };

  const handleRejectBill = async (billId: number) => {
    if (!board) return;
    setError(null);
    try {
      await rejectContractorBill(billId);
      await reloadProject(board.project_id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to reject bill.");
    }
  };

  const openPaymentModal = (bill: ContractorBill) => {
    setPayBill(bill);
    setPAmount(String(bill.balance_remaining));
    setPRef("");
    setModalError(null);
    setModalMode("payment");
  };

  const handleRecordPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board || !payBill) return;
    setSaving(true);
    setModalError(null);
    try {
      await recordContractorPayment(board.project_id, {
        bill_id: payBill.id,
        payment_date: pDate,
        amount_paid: Number(pAmount),
        payment_mode: pMode,
        reference_number: pRef || null,
      });
      await reloadProject(board.project_id);
      setModalMode(null);
      setPayBill(null);
      setActiveTab("payments");
    } catch (err) {
      setModalError(
        err instanceof ApiError ? err.message : "Unable to record payout."
      );
    } finally {
      setSaving(false);
    }
  };

  if (projects.length === 0 || !board) {
    return (
      <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center text-sm text-spr-text-secondary">
        Create a project first to manage contractors, work orders, and milestone
        payouts.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-semibold">
            Contractors &amp; Payments
          </h1>
          <p className="text-sm text-spr-text-secondary">
            Contractor list, work orders, stage-checked bills, and security hold
            balances.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={openCreateVendorModal}
            className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs font-semibold text-spr-text-primary shadow-xs transition hover:bg-spr-subtle"
          >
            <Plus className="h-3.5 w-3.5 text-spr-accent" />
            Add Contractor
          </button>
          <button
            type="button"
            onClick={() => {
              setModalError(null);
              setWoVendorId(String(vendors.find((v) => v.is_active)?.id ?? vendors[0]?.id ?? ""));
              setModalMode("work_order");
            }}
            className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs font-semibold text-spr-text-primary shadow-xs transition hover:bg-spr-subtle"
          >
            <Briefcase className="h-3.5 w-3.5 text-spr-accent" />
            Give Work Order
          </button>
          <button
            type="button"
            disabled={board.work_orders.length === 0}
            onClick={() => {
              setModalError(null);
              setBWoId(String(board.work_orders[0]?.id ?? ""));
              setModalMode("bill");
            }}
            className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-3.5 py-2 text-xs font-semibold text-spr-text-inverse shadow-xs transition hover:bg-spr-accent-hover disabled:opacity-50"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Bill / Advance
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          variant="tint-indigo"
          size="sm"
          label={
            <TermTooltip
              term="kpi_active_work_orders"
              label="Active Work Orders"
              align="left"
            />
          }
          value={board.active_work_orders_count}
          icon={<Briefcase className="h-4 w-4" />}
        />
        <KpiCard
          variant="solid-emerald"
          size="sm"
          label={
            <TermTooltip
              term="kpi_contractor_paid"
              label="Total Paid to Contractors"
              align="left"
            />
          }
          value={formatInr(board.total_paid_amount)}
          icon={<Banknote className="h-4 w-4" />}
        />
        <KpiCard
          variant="solid-indigo"
          size="sm"
          label={
            <TermTooltip
              term="kpi_contractor_retention"
              label="Security Hold (Retention)"
              align="right"
            />
          }
          value={formatInr(board.total_retention_held)}
          icon={<ShieldCheck className="h-4 w-4" />}
        />
        <KpiCard
          variant="solid-terracotta"
          size="sm"
          label={
            <TermTooltip
              term="kpi_contractor_balance"
              label="Approved Balance to Pay"
              align="right"
            />
          }
          value={formatInr(board.total_net_payable)}
          icon={<IndianRupee className="h-4 w-4" />}
        />
      </div>

      {/* Section View Tabs */}
      <UnderlineTabs
        ariaLabel="Contractor sections"
        activeId={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "ledger", label: "Contractor Balances", icon: IndianRupee },
          {
            id: "bills",
            label: "Work Orders & Bills",
            icon: ClipboardList,
            count: board.bills.length,
          },
          {
            id: "payments",
            label: "Payments Done",
            icon: Banknote,
            count: board.payments.length,
          },
          {
            id: "directory",
            label: "Contractor List",
            icon: Users,
            count: visibleContractors.length,
          },
        ]}
      />

      {loadingBoard ? (
        <div className="flex items-center gap-2 rounded-2xl border border-spr-border bg-spr-surface p-8 text-sm text-spr-text-muted">
          <Loader2 className="h-4 w-4 animate-spin" />
          Loading contractor ledger...
        </div>
      ) : activeTab === "ledger" ? (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold">
                Project Contractor Ledger ({board.vendor_ledger.length})
              </h2>
              <p className="text-xs text-spr-text-secondary">
                Opening balance, work order value, bills, retention, payouts,
                and per-contractor statement downloads.
              </p>
            </div>
            <button
              type="button"
              disabled={downloadingCsv}
              onClick={async () => {
                setDownloadingCsv(true);
                setError(null);
                try {
                  await downloadProjectLedgerSummaryCsv(
                    "contractors",
                    board.project_id
                  );
                } catch (err) {
                  setError(
                    err instanceof ApiError
                      ? err.message
                      : "Failed to download contractor balances CSV."
                  );
                } finally {
                  setDownloadingCsv(false);
                }
              }}
              className="inline-flex items-center gap-1.5 rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-subtle disabled:opacity-60"
            >
              <Download className="h-3.5 w-3.5 text-spr-accent" />
              Download Summary CSV
            </button>
          </div>
          {board.vendor_ledger.length === 0 ? (
            <p className="py-6 text-center text-sm text-spr-text-muted">
              No work orders or bills recorded for this project yet.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-spr-border">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="bg-spr-table-header text-[11px] font-bold uppercase tracking-wider text-spr-table-header-text">
                    <th className="py-3 pl-4 pr-4">Contractor</th>
                    <th className="py-3 pr-4">Opening Bal.</th>
                    <th className="py-3 pr-4">Contract Value</th>
                    <th className="py-3 pr-4">Gross Billed</th>
                    <th className="py-3 pr-4">Advances Paid</th>
                    <th className="py-3 pr-4">
                      <TermTooltip
                        term="retention"
                        label="Retention Held"
                        align="left"
                      />
                    </th>
                    <th className="py-3 pr-4">Total Paid</th>
                    <th className="py-3 pr-4">Net Payable</th>
                    <th className="py-3 pr-4 text-right">Ledger</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-spr-border">
                  {board.vendor_ledger.map((row) => (
                    <tr key={row.vendor_id} className="hover:bg-spr-subtle/50">
                      <td className="py-3 pl-4 pr-4">
                        <p className="font-semibold">{row.vendor_name}</p>
                        <p className="text-xs text-spr-text-muted">
                          {tradeLabel(row.vendor_type)}
                        </p>
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs tabular-nums text-spr-text-secondary">
                        {formatInr(row.opening_balance ?? 0)}
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs font-semibold tabular-nums">
                        {formatInr(row.total_contract_value)}
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs tabular-nums">
                        {formatInr(row.total_gross_billed)}
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs tabular-nums">
                        {formatInr(row.advances_paid)}
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs font-semibold tabular-nums text-spr-info">
                        {formatInr(row.retention_held_balance)}
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs font-bold tabular-nums text-spr-success">
                        {formatInr(row.total_paid)}
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs font-extrabold tabular-nums text-spr-text-primary">
                        {formatInr(row.net_balance_payable)}
                        {row.pending_approval_amount > 0 && (
                          <span className="block text-[10px] font-medium text-spr-warning">
                            +{formatInr(row.pending_approval_amount)} pending
                          </span>
                        )}
                      </td>
                      <td className="py-3 pr-4 text-right">
                        <button
                          type="button"
                          disabled={downloadingCsv}
                          onClick={async () => {
                            setDownloadingCsv(true);
                            setError(null);
                            try {
                              await downloadPartyLedgerCsv(
                                "contractors",
                                row.vendor_id,
                                row.vendor_name
                              );
                            } catch (err) {
                              setError(
                                err instanceof ApiError
                                  ? err.message
                                  : "Failed to download contractor ledger."
                              );
                            } finally {
                              setDownloadingCsv(false);
                            }
                          }}
                          className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-surface px-2 py-1 text-[11px] font-medium text-spr-text-primary hover:bg-spr-subtle disabled:opacity-60"
                        >
                          <Download className="h-3 w-3 text-spr-accent" />
                          Ledger
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      ) : activeTab === "bills" ? (
        (() => {
          const dateRangeInvalid = Boolean(
            billFromDate && billToDate && billFromDate > billToDate
          );
          const filteredBills = board.bills.filter((b) => {
            if (billFromDate && b.bill_date < billFromDate) return false;
            if (billToDate && b.bill_date > billToDate) return false;
            return true;
          });
          const billsByWo = new Map<number, ContractorBill[]>();
          const workOrderIds = new Set(board.work_orders.map((wo) => wo.id));
          const unlinkedBills: ContractorBill[] = [];
          for (const bill of filteredBills) {
            if (workOrderIds.has(bill.work_order_id)) {
              const list = billsByWo.get(bill.work_order_id) ?? [];
              list.push(bill);
              billsByWo.set(bill.work_order_id, list);
            } else {
              unlinkedBills.push(bill);
            }
          }

          const allCollapsed =
            board.work_orders.length > 0 &&
            board.work_orders.every((wo) => Boolean(collapsedWoIds[wo.id]));

          const toggleWorkOrder = (woId: number) => {
            setCollapsedWoIds((prev) => ({ ...prev, [woId]: !prev[woId] }));
          };

          const toggleAllWorkOrders = () => {
            if (allCollapsed) {
              setCollapsedWoIds({});
              return;
            }
            const next: Record<number, boolean> = {};
            for (const wo of board.work_orders) {
              next[wo.id] = true;
            }
            setCollapsedWoIds(next);
          };

          const renderBillCard = (bill: ContractorBill) => {
            const badge = BILL_STATUS_BADGE[bill.status];
            return (
              <div
                key={bill.id}
                className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-spr-border bg-spr-subtle p-3.5"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-semibold">
                      {bill.bill_number}
                    </span>
                    <span className="rounded bg-spr-surface px-2 py-0.5 text-[11px] font-medium text-spr-text-secondary">
                      {BILL_TYPE_LABELS[bill.bill_type]}
                    </span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${badge.className}`}
                    >
                      {badge.label}
                    </span>
                    <span className="font-mono text-[11px] text-spr-text-muted">
                      {bill.bill_date}
                    </span>
                  </div>

                  {bill.milestone_label && (
                    <div className="flex flex-wrap items-center gap-2 text-xs">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-medium ${
                          bill.milestone_gate_passed
                            ? "bg-spr-success/15 text-spr-success"
                            : "bg-spr-warning/15 text-spr-warning"
                        }`}
                      >
                        {bill.milestone_gate_passed ? (
                          <ShieldCheck className="h-3.5 w-3.5" />
                        ) : (
                          <Lock className="h-3.5 w-3.5" />
                        )}
                        {bill.milestone_label} (
                        {bill.milestone_completion_percentage ?? 0}%
                        {bill.milestone_is_verified
                          ? " · Verified"
                          : " · Unverified"}
                        )
                      </span>
                    </div>
                  )}

                  <p className="text-xs text-spr-text-muted">
                    Gross {formatInr(bill.gross_amount)} · Retention{" "}
                    {formatInr(bill.retention_held)} · Adv Adj{" "}
                    {formatInr(bill.advance_adjusted)} ·{" "}
                    <span className="font-semibold text-spr-text-primary">
                      Net {formatInr(bill.net_payable)}
                    </span>{" "}
                    (Bal: {formatInr(bill.balance_remaining)})
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {canApproveBills && bill.status === "pending_approval" && (
                    <>
                      <button
                        type="button"
                        onClick={() => void handleApproveBill(bill.id)}
                        className="inline-flex items-center gap-1 rounded-xl bg-spr-success px-3 py-1.5 text-xs font-medium text-spr-text-inverse"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => void handleRejectBill(bill.id)}
                        className="rounded-xl border border-spr-error/40 bg-spr-error/10 px-3 py-1.5 text-xs font-medium text-spr-error"
                      >
                        Reject
                      </button>
                    </>
                  )}

                  {(bill.status === "approved" ||
                    bill.status === "partially_paid") &&
                    bill.balance_remaining > 0 && (
                      <button
                        type="button"
                        onClick={() => openPaymentModal(bill)}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-3.5 py-1.5 text-xs font-medium text-spr-text-inverse hover:bg-spr-accent-hover"
                      >
                        <Banknote className="h-3.5 w-3.5" />
                        Pay Contractor
                      </button>
                    )}
                </div>
              </div>
            );
          };

          return (
            <div className="space-y-4">
              <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-base font-semibold">
                      Work Orders &amp; Milestone-Linked Bills
                    </h2>
                    <p className="text-xs text-spr-text-secondary">
                      Each Work Order expands to show all its milestone bills and
                      advances.
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      disabled={downloadingCsv || dateRangeInvalid}
                      onClick={async () => {
                        setDownloadingCsv(true);
                        setError(null);
                        try {
                          await downloadBulkCsv(
                            "contractor_bills",
                            false,
                            board.project_id,
                            {
                              fromDate: billFromDate || undefined,
                              toDate: billToDate || undefined,
                            }
                          );
                        } catch (err) {
                          setError(
                            err instanceof ApiError
                              ? err.message
                              : "Failed to download contractor bills CSV."
                          );
                        } finally {
                          setDownloadingCsv(false);
                        }
                      }}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-subtle disabled:opacity-60"
                    >
                      <Download className="h-3.5 w-3.5 text-spr-accent" />
                      Download CSV
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setError(null);
                        setImportModalKind("contractor_bills");
                      }}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-subtle"
                    >
                      <Upload className="h-3.5 w-3.5 text-spr-accent" />
                      Upload CSV
                    </button>
                    {board.work_orders.length > 0 && (
                      <button
                        type="button"
                        onClick={toggleAllWorkOrders}
                        className="rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-xs font-medium text-spr-text-secondary hover:bg-spr-elevated hover:text-spr-text-primary"
                      >
                        {allCollapsed ? "Expand All" : "Collapse All"}
                      </button>
                    )}
                  </div>
                </div>

                <div className="mb-4 flex flex-wrap items-end gap-2 rounded-xl border border-spr-border/70 bg-spr-subtle/50 px-3 py-2.5">
                  <div className="space-y-1">
                    <label
                      htmlFor="contractor-bills-from-date"
                      className="block text-[11px] font-medium text-spr-text-secondary"
                    >
                      From Date
                    </label>
                    <input
                      id="contractor-bills-from-date"
                      type="date"
                      value={billFromDate}
                      onChange={(e) => setBillFromDate(e.target.value)}
                      className="h-9 rounded-lg border border-spr-border bg-spr-surface px-2.5 text-xs text-spr-text-primary"
                    />
                  </div>
                  <div className="space-y-1">
                    <label
                      htmlFor="contractor-bills-to-date"
                      className="block text-[11px] font-medium text-spr-text-secondary"
                    >
                      To Date
                    </label>
                    <input
                      id="contractor-bills-to-date"
                      type="date"
                      value={billToDate}
                      onChange={(e) => setBillToDate(e.target.value)}
                      className="h-9 rounded-lg border border-spr-border bg-spr-surface px-2.5 text-xs text-spr-text-primary"
                    />
                  </div>
                  {(billFromDate || billToDate) && (
                    <button
                      type="button"
                      onClick={() => {
                        setBillFromDate("");
                        setBillToDate("");
                      }}
                      className="h-9 rounded-lg border border-spr-border bg-spr-surface px-2.5 text-xs font-medium text-spr-text-secondary hover:bg-spr-elevated hover:text-spr-text-primary"
                    >
                      Clear Dates
                    </button>
                  )}
                  <span className="ml-auto text-xs text-spr-text-secondary">
                    Showing <strong>{filteredBills.length}</strong>
                    {billFromDate || billToDate
                      ? ` of ${board.bills.length}`
                      : ""}{" "}
                    bill(s)
                  </span>
                  {dateRangeInvalid && (
                    <span className="w-full text-xs font-medium text-spr-error">
                      From Date cannot be after To Date.
                    </span>
                  )}
                </div>

                {board.work_orders.length === 0 ? (
                  <p className="py-6 text-center text-sm text-spr-text-muted">
                    No work orders yet. Click &ldquo;Give Work Order&rdquo; to
                    assign a contractor.
                  </p>
                ) : (
                  <div className="space-y-3">
                    {board.work_orders.map((wo) => {
                      const woBills = billsByWo.get(wo.id) ?? [];
                      const isExpanded = !collapsedWoIds[wo.id];
                      const pendingCount = woBills.filter(
                        (b) => b.status === "pending_approval"
                      ).length;
                      const netBilled = woBills
                        .filter((b) => b.status !== "rejected")
                        .reduce((sum, b) => sum + b.net_payable, 0);
                      const unpaidBalance = woBills
                        .filter((b) => b.status !== "rejected")
                        .reduce((sum, b) => sum + b.balance_remaining, 0);

                      return (
                        <article
                          key={wo.id}
                          className="overflow-hidden rounded-xl border border-spr-border bg-spr-surface"
                        >
                          <div className="flex flex-col gap-3 bg-spr-subtle/70 px-4 py-3.5 sm:flex-row sm:items-center sm:justify-between">
                            <button
                              type="button"
                              aria-expanded={isExpanded}
                              onClick={() => toggleWorkOrder(wo.id)}
                              className="flex min-w-0 flex-1 items-start gap-2.5 text-left"
                            >
                              <span className="mt-0.5 shrink-0 rounded-md border border-spr-border bg-spr-surface p-1 text-spr-text-secondary">
                                {isExpanded ? (
                                  <ChevronDown className="h-3.5 w-3.5" />
                                ) : (
                                  <ChevronRight className="h-3.5 w-3.5" />
                                )}
                              </span>
                              <div className="min-w-0 space-y-1">
                                <div className="flex flex-wrap items-center gap-2">
                                  <span className="font-mono text-xs font-bold text-spr-text-primary">
                                    {wo.work_order_number}
                                  </span>
                                  <span className="text-sm font-semibold text-spr-text-primary">
                                    {wo.vendor_name}
                                  </span>
                                  <span className="rounded-full border border-spr-border bg-spr-surface px-2 py-0.5 text-[11px] font-medium text-spr-text-secondary">
                                    Retention {wo.retention_percentage}%
                                  </span>
                                  <span className="rounded-full bg-spr-surface px-2 py-0.5 text-[11px] font-medium text-spr-text-secondary">
                                    {woBills.length}{" "}
                                    {woBills.length === 1 ? "bill" : "bills"}
                                  </span>
                                  {pendingCount > 0 && (
                                    <span className="rounded-full bg-spr-warning/15 px-2 py-0.5 text-[11px] font-medium text-spr-warning">
                                      {pendingCount} pending
                                    </span>
                                  )}
                                </div>
                                <p className="text-xs text-spr-text-secondary">
                                  {wo.scope_description}
                                </p>
                              </div>
                            </button>

                            <div className="flex flex-wrap items-center justify-between gap-3 sm:justify-end">
                              <div className="text-left text-xs tabular-nums sm:text-right">
                                <p className="font-mono font-semibold text-spr-accent">
                                  Contract: {formatInr(wo.contract_amount)}
                                </p>
                                <p className="text-[11px] text-spr-text-muted">
                                  Net Billed {formatInr(netBilled)} · Bal{" "}
                                  {formatInr(unpaidBalance)}
                                </p>
                              </div>
                              <button
                                type="button"
                                onClick={() => {
                                  setModalError(null);
                                  setBWoId(String(wo.id));
                                  setModalMode("bill");
                                }}
                                className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs font-semibold text-spr-text-primary hover:bg-spr-elevated"
                              >
                                <Plus className="h-3.5 w-3.5 text-spr-accent" />
                                Add Bill
                              </button>
                            </div>
                          </div>

                          {isExpanded && (
                            <div className="border-t border-spr-border bg-spr-surface p-3.5">
                              {woBills.length === 0 ? (
                                <p className="py-2 text-center text-xs text-spr-text-muted">
                                  No bills or advances raised under{" "}
                                  {wo.work_order_number} yet.
                                </p>
                              ) : (
                                <div className="space-y-2.5">
                                  {woBills.map((bill) => renderBillCard(bill))}
                                </div>
                              )}
                            </div>
                          )}
                        </article>
                      );
                    })}
                  </div>
                )}
              </section>

              {unlinkedBills.length > 0 && (
                <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
                  <h3 className="mb-3 text-sm font-semibold">
                    Other Contractor Bills
                  </h3>
                  <div className="space-y-2.5">
                    {unlinkedBills.map((bill) => renderBillCard(bill))}
                  </div>
                </section>
              )}
            </div>
          );
        })()
      ) : activeTab === "payments" ? (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <h2 className="mb-4 text-base font-semibold">Payments Done</h2>
          {board.payments.length === 0 ? (
            <p className="py-6 text-center text-sm text-spr-text-muted">
              No contractor payouts recorded yet.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-spr-border">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="bg-spr-table-header text-[11px] font-bold uppercase tracking-wider text-spr-table-header-text">
                    <th className="py-3 pl-4 pr-4">Payment #</th>
                    <th className="py-3 pr-4">Date</th>
                    <th className="py-3 pr-4">Contractor</th>
                    <th className="py-3 pr-4">Bill #</th>
                    <th className="py-3 pr-4">Mode / Ref</th>
                    <th className="py-3 pr-4">Amount Paid</th>
                    <th className="py-3 pr-4 text-right">Notify</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-spr-border">
                  {board.payments.map((p) => {
                    const c = vendors.find((v) => v.id === p.vendor_id);
                    return (
                      <tr key={p.id}>
                        <td className="py-3 pr-4 font-mono text-xs font-semibold">
                          {p.payment_number}
                        </td>
                        <td className="py-3 pr-4 font-mono text-xs">
                          {p.payment_date}
                        </td>
                        <td className="py-3 pr-4">{p.vendor_name}</td>
                        <td className="py-3 pr-4 font-mono text-xs">
                          {p.bill_number}
                        </td>
                        <td className="py-3 pr-4 text-xs text-spr-text-secondary">
                          {modeLabel(p.payment_mode)}
                          {p.reference_number ? ` · ${p.reference_number}` : ""}
                        </td>
                        <td className="py-3 pr-4 font-mono text-xs font-semibold text-spr-success">
                          {formatInr(p.amount_paid)}
                        </td>
                        <td className="py-3 text-right">
                          <button
                            type="button"
                            onClick={() =>
                              setNotifyPreset({
                                title: `Notify Contractor (${p.payment_number})`,
                                eventKey: "contractor_payout_recorded",
                                projectId: p.project_id,
                                defaultMode: "user_whatsapp",
                                recipientName: p.vendor_name,
                                recipientPhone: c?.phone ?? "",
                                recipientRole: "contractor",
                                referenceType: "contractor_payment",
                                referenceId: p.id,
                                initialMessage: `SPR Payout ${p.payment_number} (${board.project_name}): Paid ${formatInr(p.amount_paid)} via ${modeLabel(p.payment_mode)} against Bill ${p.bill_number}.${p.reference_number ? ` Ref: ${p.reference_number}.` : ""}`,
                              })
                            }
                            className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                          >
                            <Send className="h-3 w-3 text-spr-accent" />
                            Notify
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      ) : (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold">
              Contractor List
            </h2>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={downloadingCsv}
                onClick={async () => {
                  setError(null);
                  setDownloadingCsv(true);
                  try {
                    await downloadBulkCsv("contractors", false);
                  } catch (err) {
                    setError(
                      err instanceof ApiError
                        ? err.message
                        : "Failed to download contractors CSV."
                    );
                  } finally {
                    setDownloadingCsv(false);
                  }
                }}
                className="inline-flex items-center gap-1.5 rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-subtle disabled:opacity-60"
              >
                <Download className="h-3.5 w-3.5 text-spr-accent" />
                Download CSV
              </button>
              <button
                type="button"
                onClick={() => {
                  setError(null);
                  setImportModalKind("contractors");
                }}
                className="inline-flex items-center gap-1.5 rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-subtle"
              >
                <Upload className="h-3.5 w-3.5 text-spr-accent" />
                Upload CSV
              </button>
              <button
                type="button"
                aria-pressed={showDeactivated}
                onClick={() => setShowDeactivated((prev) => !prev)}
                className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
                  showDeactivated
                    ? "border-spr-accent/40 bg-spr-accent/10 text-spr-accent"
                    : "border-spr-border bg-spr-subtle text-spr-text-secondary hover:bg-spr-elevated hover:text-spr-text-primary"
                }`}
              >
                {showDeactivated ? (
                  <EyeOff className="h-3.5 w-3.5" />
                ) : (
                  <Eye className="h-3.5 w-3.5" />
                )}
                {showDeactivated
                  ? "Hide deactivated"
                  : `Show deactivated (${deactivatedCount})`}
              </button>
              <ManageMasterLink
                tab="contractor_trade"
                isOwner={userRole === "owner"}
                label="Edit work types"
              />
            </div>
          </div>
          {visibleContractors.length === 0 ? (
            <div className="rounded-xl border border-spr-border bg-spr-subtle p-6 text-center text-sm text-spr-text-secondary">
              {deactivatedCount > 0
                ? `All ${deactivatedCount} contractor(s) are currently deactivated.`
                : "No contractors added yet."}
              {deactivatedCount > 0 && !showDeactivated && (
                <div className="mt-3">
                  <button
                    type="button"
                    onClick={() => setShowDeactivated(true)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-spr-border bg-spr-surface px-3 py-1.5 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    Show deactivated ({deactivatedCount})
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {visibleContractors.map((v) => (
              <article
                key={v.id}
                className={`rounded-xl border border-spr-border bg-spr-subtle p-4 text-sm ${
                  v.is_active ? "" : "opacity-70"
                }`}
              >
                <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="font-semibold">{v.name}</h3>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                          v.is_active
                            ? "bg-spr-success/15 text-spr-success"
                            : "bg-spr-surface text-spr-text-muted"
                        }`}
                      >
                        {v.is_active ? "Active" : "Inactive"}
                      </span>
                    </div>
                    <p className="text-xs text-spr-text-muted">
                      {tradeLabel(v.vendor_type)} · {v.city}
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5 sm:shrink-0">
                    <span className="font-mono text-xs text-spr-text-secondary">
                      {v.phone}
                    </span>
                    <button
                      type="button"
                      disabled={downloadingCsv}
                      onClick={async () => {
                        setDownloadingCsv(true);
                        setError(null);
                        try {
                          await downloadPartyLedgerCsv(
                            "contractors",
                            v.id,
                            v.name
                          );
                        } catch (err) {
                          setError(
                            err instanceof ApiError
                              ? err.message
                              : "Failed to download contractor ledger."
                          );
                        } finally {
                          setDownloadingCsv(false);
                        }
                      }}
                      className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-surface px-2 py-1 text-[11px] font-medium text-spr-text-primary hover:bg-spr-elevated disabled:opacity-60"
                    >
                      <Download className="h-3 w-3 text-spr-accent" />
                      Ledger
                    </button>
                    <button
                      type="button"
                      onClick={() => openEditVendorModal(v)}
                      className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-surface px-2 py-1 text-[11px] font-medium text-spr-text-primary hover:bg-spr-elevated"
                    >
                      <Edit3 className="h-3 w-3" />
                      Edit
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleToggleVendorActive(v)}
                      className="rounded-lg border border-spr-border bg-spr-surface px-2 py-1 text-[11px] font-medium text-spr-text-secondary hover:bg-spr-elevated"
                    >
                      {v.is_active ? "Deactivate" : "Activate"}
                    </button>
                  </div>
                </div>

                {v.agreed_rate_summary && (
                  <p className="mt-2 rounded-lg bg-spr-surface px-3 py-1.5 text-xs font-medium text-spr-accent">
                    Agreed Rates: {v.agreed_rate_summary}
                  </p>
                )}

                <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-spr-text-secondary">
                  <div>PAN: {v.pan_number ?? "-"}</div>
                  <div>GSTIN: {v.gst_number ?? "-"}</div>
                  <div>Bank: {v.bank_name ?? "-"}</div>
                  <div>
                    A/C:{" "}
                    {v.bank_account_number
                      ? `${v.bank_account_number} (${v.bank_ifsc ?? ""})`
                      : "-"}
                  </div>
                </div>
              </article>
            ))}
            </div>
          )}
        </section>
      )}

      {/* Modals */}
      {modalMode && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="contractor-modal-title"
          className="fixed inset-0 z-50 flex items-end justify-center bg-spr-inverse/60 p-0 sm:items-center sm:p-4"
        >
          <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-2xl border border-spr-border bg-spr-surface p-6 sm:rounded-2xl">
            <div className="flex items-center justify-between">
              <h2 id="contractor-modal-title" className="text-lg font-semibold">
                {modalMode === "vendor"
                  ? editingVendor
                    ? `Edit Contractor (${editingVendor.name})`
                    : "Add Contractor"
                  : modalMode === "work_order"
                    ? "Give Work Order"
                    : modalMode === "bill"
                      ? "Add Contractor Bill / Advance"
                      : `Pay Contractor (${payBill?.bill_number ?? ""})`}
              </h2>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => {
                  setModalMode(null);
                  setEditingVendor(null);
                }}
                className="rounded-lg border border-spr-border bg-spr-subtle p-1.5"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {modalError && (
              <div className="mt-3 flex items-center gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{modalError}</span>
              </div>
            )}

            {modalMode === "vendor" && (
              <form onSubmit={handleSaveVendor} className="mt-4 space-y-3">
                <input
                  type="text"
                  required
                  disabled={Boolean(editingVendor)}
                  value={vName}
                  onChange={(e) => setVName(e.target.value)}
                  placeholder="Business / Contractor Name"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm disabled:opacity-60"
                />
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <div className="space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <label className="block text-[11px] font-medium text-spr-text-secondary">
                        Work Type *
                      </label>
                      <ManageMasterLink
                        tab="contractor_trade"
                        isOwner={userRole === "owner"}
                      />
                    </div>
                    <select
                      disabled={Boolean(editingVendor)}
                      value={vType}
                      onChange={(e) => setVType(e.target.value as VendorType)}
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm disabled:opacity-60"
                    >
                      {effectiveTradeOptions.map((opt) => (
                        <option key={opt.code} value={opt.code}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Phone *
                    </label>
                    <input
                      type="tel"
                      inputMode="numeric"
                      maxLength={14}
                      required
                      value={vPhone}
                      onChange={(e) =>
                        setVPhone(sanitizeIndianMobileInput(e.target.value))
                      }
                      placeholder="10-digit mobile *"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <input
                    type="text"
                    value={vContact}
                    onChange={(e) => setVContact(e.target.value)}
                    placeholder="Contact Person"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="email"
                    value={vEmail}
                    onChange={(e) => setVEmail(e.target.value)}
                    placeholder="Email (optional)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <input
                    type="text"
                    maxLength={10}
                    value={vPan}
                    onChange={(e) => setVPan(e.target.value.toUpperCase())}
                    placeholder="PAN (e.g. ABCDE1234F)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm uppercase"
                  />
                  <input
                    type="text"
                    maxLength={15}
                    value={vGst}
                    onChange={(e) => setVGst(e.target.value.toUpperCase())}
                    placeholder="GSTIN (15-char)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm uppercase"
                  />
                </div>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-3">
                  <input
                    type="text"
                    value={vBankName}
                    onChange={(e) => setVBankName(e.target.value)}
                    placeholder="Bank Name"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="text"
                    value={vAccountNo}
                    onChange={(e) => setVAccountNo(e.target.value)}
                    placeholder="Account #"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="text"
                    maxLength={11}
                    value={vIfsc}
                    onChange={(e) => setVIfsc(e.target.value.toUpperCase())}
                    placeholder="IFSC (11-char)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm uppercase"
                  />
                </div>
                <input
                  type="text"
                  value={vRate}
                  onChange={(e) => setVRate(e.target.value)}
                  placeholder="Agreed rates (e.g. ₹245/sq.ft civil)"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
                <div className="rounded-xl border border-spr-border bg-spr-subtle/50 p-3 space-y-2">
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-spr-text-secondary">
                    Opening Balance (Optional — Carried Forward)
                  </p>
                  <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                    <div className="space-y-1">
                      <label className="block text-[11px] font-medium text-spr-text-secondary">
                        Opening Balance (₹)
                      </label>
                      <input
                        type="number"
                        step="0.01"
                        value={vOpeningBalance}
                        onChange={(e) => setVOpeningBalance(e.target.value)}
                        onWheel={(e) => e.currentTarget.blur()}
                        placeholder="0 (use -ve for advance)"
                        className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-sm"
                      />
                    </div>
                    <div className="space-y-1">
                      <label className="block text-[11px] font-medium text-spr-text-secondary">
                        As-Of Date
                      </label>
                      <input
                        type="date"
                        value={vOpeningDate}
                        onChange={(e) => setVOpeningDate(e.target.value)}
                        className="h-10 w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-sm"
                      />
                    </div>
                  </div>
                  <input
                    type="text"
                    value={vOpeningNotes}
                    onChange={(e) => setVOpeningNotes(e.target.value)}
                    placeholder="Opening balance note (e.g. Carried forward balance)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-sm"
                  />
                </div>
                {editingVendor && (
                  <label className="flex items-center gap-2 text-xs font-medium text-spr-text-secondary">
                    <input
                      type="checkbox"
                      checked={vActive}
                      onChange={(e) => setVActive(e.target.checked)}
                    />
                    Active contractor (available for new Work Orders)
                  </label>
                )}
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  {editingVendor ? "Update Contractor" : "Save Contractor"}
                </button>
              </form>
            )}

            {modalMode === "work_order" && (
              <form onSubmit={handleCreateWorkOrder} className="mt-4 space-y-3">
                <select
                  value={woVendorId}
                  onChange={(e) => setWoVendorId(e.target.value)}
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                >
                  {vendors
                    .filter((v) => v.is_active)
                    .map((v) => (
                      <option key={v.id} value={String(v.id)}>
                        {v.name} ({tradeLabel(v.vendor_type)})
                      </option>
                    ))}
                </select>
                <input
                  type="text"
                  required
                  value={woScope}
                  onChange={(e) => setWoScope(e.target.value)}
                  placeholder="Work scope description"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Contract Amount (₹) *
                    </label>
                    <input
                      type="number"
                      min={1}
                      step="0.01"
                      required
                      value={woAmount}
                      onChange={(e) => setWoAmount(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="Contract Amount ₹"
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      <TermTooltip
                        term="retention"
                        label="Security Hold %"
                        align="right"
                      />
                    </label>
                    <input
                      type="number"
                      min={0}
                      max={25}
                      step="0.5"
                      value={woRetention}
                      onChange={(e) => setWoRetention(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="Security Hold %"
                      className="no-spinner w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  Save Work Order
                </button>
              </form>
            )}

            {modalMode === "bill" && (
              <form onSubmit={handleCreateBill} className="mt-4 space-y-3">
                <select
                  value={bWoId}
                  onChange={(e) => setBWoId(e.target.value)}
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                >
                  {board.work_orders.map((wo) => (
                    <option key={wo.id} value={String(wo.id)}>
                      {wo.work_order_number} · {wo.vendor_name}
                    </option>
                  ))}
                </select>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <select
                    value={bType}
                    onChange={(e) =>
                      setBType(e.target.value as ContractorBillType)
                    }
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  >
                    {Object.entries(BILL_TYPE_LABELS).map(([val, label]) => (
                      <option key={val} value={val}>
                        {label}
                      </option>
                    ))}
                  </select>
                  <input
                    type="date"
                    required
                    value={bDate}
                    onChange={(e) => setBDate(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label className="block text-[11px] font-medium text-spr-text-secondary">
                    <TermTooltip
                      term="milestone_gate"
                      label="Linked Work Stage"
                      align="left"
                    />
                  </label>
                  <select
                    value={bMilestoneId}
                    onChange={(e) => setBMilestoneId(e.target.value)}
                    className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  >
                    <option value="">No Work Stage (Advance / General)</option>
                    {milestones.map((m) => (
                      <option key={m.id} value={String(m.id)}>
                        {m.floor_name ? `${m.floor_name} · ` : ""}
                        {m.stage_name} ({m.completion_percentage}%
                        {m.is_verified ? " Verified" : ""})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Gross Amount (₹) *
                    </label>
                    <input
                      type="number"
                      min={1}
                      step="0.01"
                      required
                      value={bGross}
                      onChange={(e) => setBGross(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="Gross Amount ₹"
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      <TermTooltip
                        term="advance_adj"
                        label="Minus Advance Paid (₹)"
                        align="right"
                      />
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="0.01"
                      value={bAdvanceAdj}
                      onChange={(e) => setBAdvanceAdj(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="Minus Advance ₹"
                      className="no-spinner w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <input
                  type="text"
                  value={bNotes}
                  onChange={(e) => setBNotes(e.target.value)}
                  placeholder="Bill notes (optional)"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  Submit Bill for Approval
                </button>
              </form>
            )}

            {modalMode === "payment" && payBill && (
              <form onSubmit={handleRecordPayment} className="mt-4 space-y-3">
                <p className="rounded-xl bg-spr-subtle p-3 text-xs text-spr-text-secondary">
                  Paying <span className="font-semibold">{payBill.vendor_name}</span>{" "}
                  for <span className="font-mono">{payBill.bill_number}</span> ·
                  Balance due: {formatInr(payBill.balance_remaining)}
                </p>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Payment Amount (₹) *
                    </label>
                    <input
                      type="number"
                      min={1}
                      max={payBill.balance_remaining}
                      step="0.01"
                      required
                      value={pAmount}
                      onChange={(e) => setPAmount(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="Amount ₹"
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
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
                </div>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <div className="space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <label className="block text-[11px] font-medium text-spr-text-secondary">
                        Payment Mode *
                      </label>
                      <ManageMasterLink
                        tab="payment_mode"
                        isOwner={userRole === "owner"}
                      />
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
                      UTR / Cheque / Ref #
                    </label>
                    <input
                      type="text"
                      value={pRef}
                      onChange={(e) => setPRef(e.target.value)}
                      placeholder="UTR / Cheque / Ref #"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  Confirm Payout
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
      {importModalKind === "contractors" && (
        <BulkCsvImportModal
          kind="contractors"
          title="Upload Contractors List (CSV)"
          description="Upload contractors in bulk with 10-digit Indian mobile numbers, work type codes (e.g. civil_contractor), and optional PAN, GSTIN, and bank details."
          onClose={() => setImportModalKind(null)}
          onImported={async () => {
            setVendors(await fetchVendors());
          }}
        />
      )}
      {importModalKind === "contractor_bills" && board && (
        <BulkCsvImportModal
          kind="contractor_bills"
          projectId={board.project_id}
          allowUpdateExisting={false}
          title="Upload Contractor Bills (CSV)"
          description="Bulk upload milestone bills, advances, or retention releases linked by work_order_number (retention % auto-calculates if left blank)."
          onClose={() => setImportModalKind(null)}
          onImported={async () => {
            await reloadProject(board.project_id);
          }}
        />
      )}
    </div>
  );
}

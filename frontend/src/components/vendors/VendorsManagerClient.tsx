"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  Banknote,
  CheckCircle2,
  ClipboardCheck,
  Download,
  Edit3,
  Eye,
  EyeOff,
  IndianRupee,
  Loader2,
  Plus,
  Receipt,
  Send,
  ShieldCheck,
  Truck,
  Upload,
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
import { optionLabel, optionsByCategory } from "@/controllers/masterController";
import {
  approveVendorBill,
  createSupplier,
  createVendorBill,
  fetchProjectVendorBoard,
  fetchSuppliers,
  recordVendorPayment,
  rejectVendorBill,
  updateSupplier,
} from "@/controllers/vendorController";
import {
  ContractorPaymentMode,
  GRNVerificationStatus,
  MasterOption,
  ProjectSummary,
  ProjectVendorBoard,
  UserRole,
  VendorBill,
  VendorBillStatus,
  VendorBillType,
  VendorContractor,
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

const FALLBACK_MODE_LABELS: Record<string, string> = {
  neft_rtgs: "NEFT / RTGS",
  cheque: "Cheque",
  upi: "UPI",
  cash: "Cash",
};

const BILL_STATUS_BADGE: Record<
  VendorBillStatus,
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
  paid: {
    label: "Paid",
    className: "bg-spr-success/15 text-spr-success",
  },
  rejected: {
    label: "Rejected",
    className: "bg-spr-error/15 text-spr-error",
  },
};

const BILL_TYPE_LABELS: Record<VendorBillType, string> = {
  invoice: "Bill Against Order & Gate Slip",
  advance: "Order Advance (PO)",
};

const GRN_STATUS_LABELS: Record<GRNVerificationStatus, string> = {
  pending_verification: "Needs Check",
  verified: "Approved",
  flagged: "Short / Issue",
};

const formatINR = (amount: number) =>
  `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;

type VendorTab = "ledger" | "bills" | "payments" | "directory";

export function VendorsManagerClient({
  projects,
  initialSuppliers,
  initialBoard,
  masterOptions = [],
  userRole,
}: {
  projects: ProjectSummary[];
  initialSuppliers: VendorContractor[];
  initialBoard: ProjectVendorBoard | null;
  masterOptions?: MasterOption[];
  userRole: UserRole;
}) {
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
  const [suppliers, setSuppliers] =
    useState<VendorContractor[]>(initialSuppliers);
  const [board, setBoard] = useState<ProjectVendorBoard | null>(initialBoard);
  const [activeTab, setActiveTab] = useState<VendorTab>("ledger");
  const [showDeactivated, setShowDeactivated] = useState(false);
  const [importModalKind, setImportModalKind] = useState<
    null | "suppliers" | "vendor_bills"
  >(null);
  const [downloadingCsv, setDownloadingCsv] = useState(false);
  const [loadingBoard, setLoadingBoard] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);

  const [modalMode, setModalMode] = useState<
    null | "supplier" | "bill" | "payment"
  >(null);
  const [editingSupplier, setEditingSupplier] =
    useState<VendorContractor | null>(null);
  const [payBill, setPayBill] = useState<VendorBill | null>(null);

  // Add / Edit Supplier state
  const [sName, setSName] = useState("");
  const [sPhone, setSPhone] = useState("");
  const [sEmail, setSEmail] = useState("");
  const [sContact, setSContact] = useState("");
  const [sPan, setSPan] = useState("");
  const [sGst, setSGst] = useState("");
  const [sBankName, setSBankName] = useState("");
  const [sAccountNo, setSAccountNo] = useState("");
  const [sIfsc, setSIfsc] = useState("");
  const [sCreditTerms, setSCreditTerms] = useState("30");
  const [sCategories, setSCategories] = useState("");
  const [sRateSummary, setSRateSummary] = useState("");
  const [sOpeningBalance, setSOpeningBalance] = useState("0");
  const [sOpeningDate, setSOpeningDate] = useState("");
  const [sOpeningNotes, setSOpeningNotes] = useState("");
  const [sActive, setSActive] = useState(true);

  // Bills date range filter ([T5.21])
  const [billFromDate, setBillFromDate] = useState("");
  const [billToDate, setBillToDate] = useState("");

  // Log Vendor Bill state
  const activePos = useMemo(
    () => (board?.purchase_orders ?? []).filter((po) => po.status !== "cancelled"),
    [board]
  );
  const [bPoId, setBPoId] = useState(() => String(activePos[0]?.id ?? ""));
  const [bType, setBType] = useState<VendorBillType>("invoice");
  const [bInvoiceNo, setBInvoiceNo] = useState("");
  const [bDate, setBDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [bBase, setBBase] = useState("50000");
  const [bGst, setBGst] = useState("0");
  const [bTds, setBTds] = useState("0");
  const [bDebit, setBDebit] = useState("0");
  const [bAdvance, setBAdvance] = useState("0");
  const [bNotes, setBNotes] = useState("");
  const [grnQtys, setGrnQtys] = useState<Record<number, string>>({});

  // Payment state
  const [pDate, setPDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [pAmount, setPAmount] = useState("");
  const [pMode, setPMode] = useState<ContractorPaymentMode>(
    effectivePaymentModes[0]?.code ?? "neft_rtgs"
  );
  const [pRef, setPRef] = useState("");
  const [pNotes, setPNotes] = useState("");
  const [notifyPreset, setNotifyPreset] =
    useState<SendNotificationPreset | null>(null);

  const canApproveBills =
    userRole === "owner" || userRole === "project_owner";

  const grnsForSelectedPo = useMemo(() => {
    const poIdNum = Number(bPoId);
    if (!board || !poIdNum) return [];
    return board.eligible_grns.filter((g) => g.purchase_order_id === poIdNum);
  }, [board, bPoId]);

  const billNetPreview = useMemo(() => {
    return Math.max(
      0,
      (Number(bBase) || 0) +
        (Number(bGst) || 0) -
        (Number(bTds) || 0) -
        (Number(bDebit) || 0) -
        (Number(bAdvance) || 0)
    );
  }, [bBase, bGst, bTds, bDebit, bAdvance]);

  const selectProject = useCallback(async (projectId: number) => {
    setLoadingBoard(true);
    setError(null);
    try {
      const next = await fetchProjectVendorBoard(projectId);
      setBoard(next);
      const firstActive = next.purchase_orders.find(
        (po) => po.status !== "cancelled"
      );
      setBPoId(firstActive ? String(firstActive.id) : "");
      setGrnQtys({});
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to load vendor ledger."
      );
    } finally {
      setLoadingBoard(false);
    }
  }, []);

  useEffect(() => {
    if (!activeProjectId || activeProjectId === lastProjectIdRef.current) return;
    lastProjectIdRef.current = activeProjectId;
    void selectProject(activeProjectId);
  }, [activeProjectId, selectProject]);

  const refreshAll = async (projectId: number) => {
    const [nextBoard, nextSuppliers] = await Promise.all([
      fetchProjectVendorBoard(projectId),
      fetchSuppliers(),
    ]);
    setBoard(nextBoard);
    setSuppliers(nextSuppliers);
  };

  const openCreateSupplierModal = () => {
    setEditingSupplier(null);
    setSName("");
    setSPhone("");
    setSEmail("");
    setSContact("");
    setSPan("");
    setSGst("");
    setSBankName("");
    setSAccountNo("");
    setSIfsc("");
    setSCreditTerms("30");
    setSCategories("");
    setSRateSummary("");
    setSOpeningBalance("0");
    setSOpeningDate("");
    setSOpeningNotes("");
    setSActive(true);
    setModalError(null);
    setModalMode("supplier");
  };

  const openEditSupplierModal = (s: VendorContractor) => {
    setEditingSupplier(s);
    setSName(s.name);
    setSPhone(s.phone);
    setSEmail(s.email ?? "");
    setSContact(s.contact_person ?? "");
    setSPan(s.pan_number ?? "");
    setSGst(s.gst_number ?? "");
    setSBankName(s.bank_name ?? "");
    setSAccountNo(s.bank_account_number ?? "");
    setSIfsc(s.bank_ifsc ?? "");
    setSCreditTerms(String(s.credit_terms_days ?? 30));
    setSCategories(s.supplied_categories ?? "");
    setSRateSummary(s.agreed_rate_summary ?? "");
    setSOpeningBalance(String(s.opening_balance ?? 0));
    setSOpeningDate(s.opening_balance_date ?? "");
    setSOpeningNotes(s.opening_balance_notes ?? "");
    setSActive(s.is_active);
    setModalError(null);
    setModalMode("supplier");
  };

  const handleToggleSupplierActive = async (s: VendorContractor) => {
    setError(null);
    try {
      const updated = await updateSupplier(s.id, { is_active: !s.is_active });
      setSuppliers((prev) =>
        prev.map((row) => (row.id === updated.id ? updated : row))
      );
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to update supplier status."
      );
    }
  };

  const openBillModal = () => {
    setModalError(null);
    const firstPo = activePos[0];
    setBPoId(firstPo ? String(firstPo.id) : "");
    setBType("invoice");
    setBInvoiceNo("");
    setBBase("50000");
    setBGst("0");
    setBTds("0");
    setBDebit("0");
    setBAdvance("0");
    setBNotes("");
    setGrnQtys({});
    setModalMode("bill");
  };

  const toggleGrnSelection = (grnId: number, defaultQty: number, unitRate: number) => {
    setGrnQtys((prev) => {
      const next = { ...prev };
      if (next[grnId] !== undefined) {
        delete next[grnId];
      } else {
        next[grnId] = String(defaultQty);
      }
      const totalSelectedVal = grnsForSelectedPo.reduce((sum, g) => {
        const qtyVal = Number(next[g.grn_id] ?? 0);
        return sum + (qtyVal > 0 ? qtyVal * (g.po_unit_rate || unitRate) : 0);
      }, 0);
      if (totalSelectedVal > 0) {
        setBBase(String(Math.round(totalSelectedVal * 100) / 100));
      }
      return next;
    });
  };

  const updateGrnAllocationQty = (grnId: number, val: string) => {
    setGrnQtys((prev) => {
      const next = { ...prev, [grnId]: val };
      const totalSelectedVal = grnsForSelectedPo.reduce((sum, g) => {
        const qtyVal = Number(next[g.grn_id] ?? 0);
        return sum + (qtyVal > 0 ? qtyVal * g.po_unit_rate : 0);
      }, 0);
      if (totalSelectedVal > 0) {
        setBBase(String(Math.round(totalSelectedVal * 100) / 100));
      }
      return next;
    });
  };

  const handleSaveSupplier = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingSupplier) {
      const nameCheck = validateRequiredText(sName, "Supplier name", 2);
      if (nameCheck.error) {
        setModalError(nameCheck.error);
        return;
      }
    }
    const phoneCheck = validateIndianMobile(sPhone, "Phone");
    if (phoneCheck.error) {
      setModalError(phoneCheck.error);
      return;
    }
    const emailCheck = validateOptionalEmail(sEmail, "Email");
    if (emailCheck.error) {
      setModalError(emailCheck.error);
      return;
    }
    const panCheck = validateOptionalPan(sPan, "PAN");
    if (panCheck.error) {
      setModalError(panCheck.error);
      return;
    }
    const gstCheck = validateOptionalGstin(sGst);
    if (gstCheck.error) {
      setModalError(gstCheck.error);
      return;
    }
    const ifscCheck = validateOptionalIfsc(sIfsc);
    if (ifscCheck.error) {
      setModalError(ifscCheck.error);
      return;
    }

    setSaving(true);
    setModalError(null);
    try {
      if (editingSupplier) {
        await updateSupplier(editingSupplier.id, {
          phone: phoneCheck.value,
          email: emailCheck.value,
          contact_person: sContact.trim() || null,
          pan_number: panCheck.value,
          gst_number: gstCheck.value,
          bank_name: sBankName.trim() || null,
          bank_account_number: sAccountNo.trim() || null,
          bank_ifsc: ifscCheck.value,
          credit_terms_days: Number(sCreditTerms) || 0,
          supplied_categories: sCategories.trim() || null,
          agreed_rate_summary: sRateSummary.trim() || null,
          opening_balance: Number(sOpeningBalance) || 0,
          opening_balance_date: sOpeningDate || null,
          opening_balance_notes: sOpeningNotes.trim() || null,
          is_active: sActive,
        });
      } else {
        await createSupplier({
          name: sName.trim(),
          phone: phoneCheck.value,
          email: emailCheck.value,
          contact_person: sContact.trim() || null,
          pan_number: panCheck.value,
          gst_number: gstCheck.value,
          bank_name: sBankName.trim() || null,
          bank_account_number: sAccountNo.trim() || null,
          bank_ifsc: ifscCheck.value,
          credit_terms_days: Number(sCreditTerms) || 30,
          supplied_categories: sCategories.trim() || null,
          agreed_rate_summary: sRateSummary.trim() || null,
          opening_balance: Number(sOpeningBalance) || 0,
          opening_balance_date: sOpeningDate || null,
          opening_balance_notes: sOpeningNotes.trim() || null,
        });
      }
      if (board) {
        await refreshAll(board.project_id);
      } else {
        setSuppliers(await fetchSuppliers());
      }
      setEditingSupplier(null);
      setModalMode(null);
      setActiveTab("directory");
    } catch (err) {
      setModalError(
        err instanceof ApiError
          ? err.message
          : editingSupplier
            ? "Failed to update supplier."
            : "Failed to register supplier."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleCreateBill = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board || !bPoId) return;
    setSaving(true);
    setModalError(null);
    try {
      const allocations =
        bType === "invoice"
          ? Object.entries(grnQtys)
              .map(([idStr, qtyStr]) => ({
                grn_id: Number(idStr),
                billed_quantity: Number(qtyStr),
              }))
              .filter((a) => a.billed_quantity > 0)
          : [];

      await createVendorBill(board.project_id, {
        purchase_order_id: Number(bPoId),
        bill_type: bType,
        vendor_invoice_number: bInvoiceNo,
        bill_date: bDate,
        base_amount: Number(bBase),
        gst_amount: Number(bGst) || 0,
        tds_deducted: Number(bTds) || 0,
        debit_note_amount: Number(bDebit) || 0,
        advance_adjusted: Number(bAdvance) || 0,
        grn_allocations: allocations,
        notes: bNotes || null,
      });
      await refreshAll(board.project_id);
      setModalMode(null);
      setActiveTab("bills");
    } catch (err) {
      setModalError(
        err instanceof ApiError
          ? err.message
          : "Failed to log vendor invoice."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleApproveBill = async (billId: number) => {
    if (!board) return;
    setError(null);
    try {
      await approveVendorBill(billId);
      await refreshAll(board.project_id);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "3-way match gate blocked bill approval."
      );
    }
  };

  const handleRejectBill = async (billId: number) => {
    if (!board) return;
    setError(null);
    try {
      await rejectVendorBill(billId);
      await refreshAll(board.project_id);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to reject vendor bill."
      );
    }
  };

  const handleRecordPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board || !payBill) return;
    setSaving(true);
    setModalError(null);
    try {
      await recordVendorPayment(board.project_id, {
        bill_id: payBill.id,
        payment_date: pDate,
        amount_paid: Number(pAmount),
        payment_mode: pMode,
        reference_number: pRef || null,
        notes: pNotes || null,
      });
      await refreshAll(board.project_id);
      setModalMode(null);
      setPayBill(null);
      setActiveTab("payments");
    } catch (err) {
      setModalError(
        err instanceof ApiError ? err.message : "Failed to record payment."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            Material Suppliers &amp; Bill Payments
          </h1>
          <p className="text-sm text-spr-text-secondary">
            Supplier list, bills checked against Orders (PO) &amp; Gate Slips
            (GRN), and pending supplier balances
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={openCreateSupplierModal}
            className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs font-medium hover:bg-spr-subtle"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Supplier
          </button>
          <button
            type="button"
            disabled={!board || activePos.length === 0}
            onClick={openBillModal}
            className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-3.5 py-2 text-xs font-medium text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-50"
          >
            <Receipt className="h-3.5 w-3.5" />
            Add Supplier Bill / Advance
          </button>
        </div>
      </div>

      {/* KPIs */}
      {loadingBoard && (
        <div className="flex items-center gap-2 rounded-2xl border border-spr-border bg-spr-surface px-4 py-3 text-xs text-spr-text-muted">
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
          Loading vendor payables...
        </div>
      )}

      {projects.length === 0 || !board ? (
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-6 text-sm text-spr-text-secondary">
          Create a project first to track supplier purchase orders and 3-way
          matched bills.
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <KpiCard
            variant="solid-indigo"
            size="sm"
            label={
              <TermTooltip
                term="kpi_vendor_orders"
                label={`Material Orders (${board.active_pos_count})`}
                align="left"
              />
            }
            value={formatINR(board.total_po_value)}
            icon={<Receipt className="h-4 w-4" />}
          />
          <KpiCard
            variant="solid-emerald"
            size="sm"
            label={
              <TermTooltip
                term="kpi_vendor_approved_stock"
                label="Approved Gate Stock"
                align="left"
              />
            }
            value={formatINR(board.total_verified_grn_value)}
            icon={<CheckCircle2 className="h-4 w-4" />}
          />
          <KpiCard
            variant="solid-terracotta"
            size="sm"
            label={
              <TermTooltip
                term="kpi_vendor_balance"
                label="Balance to Pay"
                align="right"
              />
            }
            value={formatINR(board.total_outstanding_payable)}
            icon={<IndianRupee className="h-4 w-4" />}
          />
          <KpiCard
            variant={
              board.overdue_bills_count > 0
                ? "tint-error"
                : board.pending_bills_count > 0
                  ? "tint-warning"
                  : "tint-success"
            }
            size="sm"
            label={
              <TermTooltip
                term="kpi_vendor_unpaid_overdue"
                label="Unpaid / Overdue"
                align="right"
              />
            }
            value={board.pending_bills_count}
            subtitle={
              board.overdue_bills_count > 0
                ? `${board.overdue_bills_count} overdue bill(s)`
                : "No overdue bills"
            }
            icon={<AlertTriangle className="h-4 w-4" />}
          />
        </div>
      )}

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Section View Tabs */}
      <UnderlineTabs
        ariaLabel="Vendor sections"
        activeId={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "ledger", label: "Supplier Balances", icon: IndianRupee },
          {
            id: "bills",
            label: "Bills (Order + Gate Check)",
            icon: ClipboardCheck,
            count: board?.bills.length,
          },
          {
            id: "payments",
            label: "Payments Done",
            icon: Banknote,
            count: board?.payments.length,
          },
          {
            id: "directory",
            label: "Supplier List",
            icon: Truck,
            count: (showDeactivated
              ? suppliers
              : suppliers.filter((s) => s.is_active)
            ).length,
          },
        ]}
      />

      {board && activeTab === "ledger" && (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold">
                Supplier Balances ({board.vendor_ledger.length})
              </h2>
              <p className="text-xs text-spr-text-secondary">
                Opening balance, POs, verified gate stock, billed amounts, and
                per-supplier statement downloads.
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
                    "vendors",
                    board.project_id
                  );
                } catch (err) {
                  setError(
                    err instanceof ApiError
                      ? err.message
                      : "Failed to download supplier balances CSV."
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
            <p className="text-sm text-spr-text-secondary">
              No material vendor Purchase Orders or bills recorded for{" "}
              {board.project_name} yet.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-spr-border">
              <table className="w-full text-left text-sm">
                <thead className="bg-spr-table-header text-[11px] font-bold uppercase tracking-wider text-spr-table-header-text">
                  <tr>
                    <th className="py-3 pl-4 pr-4">Material Vendor</th>
                    <th className="py-3 pr-4 text-right">Opening Bal.</th>
                    <th className="py-3 pr-4 text-right">
                      <TermTooltip term="po" label="PO Value" align="right" />
                    </th>
                    <th className="py-3 pr-4 text-right">
                      <TermTooltip
                        term="grn"
                        label="Verified GRN"
                        align="right"
                      />
                    </th>
                    <th className="py-3 pr-4 text-right">Invoiced</th>
                    <th className="py-3 pr-4 text-right">Paid</th>
                    <th className="py-3 pr-4 text-right">Outstanding</th>
                    <th className="py-3 pr-4 text-right">
                      <TermTooltip
                        term="credit_terms"
                        label="Terms / Due"
                        align="right"
                      />
                    </th>
                    <th className="py-3 pr-4 text-right">Ledger</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-spr-border/60">
                  {board.vendor_ledger.map((row) => (
                    <tr key={row.vendor_id} className="hover:bg-spr-subtle/50">
                      <td className="py-3 pl-4 pr-4">
                        <p className="font-semibold">{row.vendor_name}</p>
                        {row.supplied_categories && (
                          <p className="text-xs text-spr-text-muted">
                            {row.supplied_categories}
                          </p>
                        )}
                      </td>
                      <td className="py-3 pr-4 text-right font-mono text-xs tabular-nums text-spr-text-secondary">
                        {formatINR(row.opening_balance ?? 0)}
                      </td>
                      <td className="py-3 pr-4 text-right font-mono text-xs font-semibold tabular-nums">
                        {formatINR(row.total_po_value)}
                      </td>
                      <td className="py-3 pr-4 text-right font-mono text-xs font-bold tabular-nums text-spr-success">
                        {formatINR(row.verified_grn_value)}
                      </td>
                      <td className="py-3 pr-4 text-right font-mono text-xs tabular-nums">
                        {formatINR(row.total_invoiced)}
                      </td>
                      <td className="py-3 pr-4 text-right font-mono text-xs font-semibold tabular-nums">
                        {formatINR(row.total_paid)}
                      </td>
                      <td className="py-3 pr-4 text-right font-mono text-xs font-extrabold tabular-nums text-spr-warning">
                        {formatINR(row.outstanding_payable)}
                      </td>
                      <td className="py-3 pr-4 text-right">
                        <span className="rounded-full bg-spr-subtle px-2.5 py-0.5 text-[11px] font-medium">
                          Net {row.credit_terms_days}d
                        </span>
                        {row.overdue_bills_count > 0 && (
                          <p className="mt-1 text-[11px] font-medium text-spr-error">
                            {row.overdue_bills_count} overdue (
                            {formatINR(row.overdue_amount)})
                          </p>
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
                                "vendors",
                                row.vendor_id,
                                row.vendor_name
                              );
                            } catch (err) {
                              setError(
                                err instanceof ApiError
                                  ? err.message
                                  : "Failed to download supplier ledger."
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
      )}

      {board && activeTab === "bills" && (() => {
        const dateRangeInvalid =
          Boolean(billFromDate && billToDate && billFromDate > billToDate);
        const filteredBills = board.bills.filter((b) => {
          if (billFromDate && b.bill_date < billFromDate) return false;
          if (billToDate && b.bill_date > billToDate) return false;
          return true;
        });
        return (
        <section className="space-y-3">
          <div className="flex flex-col gap-3 rounded-2xl border border-spr-border bg-spr-surface px-4 py-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-semibold">
                  Supplier Bills &amp; PO Advances ({filteredBills.length}
                  {billFromDate || billToDate ? ` of ${board.bills.length}` : ""})
                </h2>
                <p className="text-xs text-spr-text-secondary">
                  Filter bills by date range, export matching bills to Excel/CSV,
                  or bulk-upload PO-matched bills.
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
                        "vendor_bills",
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
                          : "Failed to download supplier bills CSV."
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
                    setImportModalKind("vendor_bills");
                  }}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-subtle"
                >
                  <Upload className="h-3.5 w-3.5 text-spr-accent" />
                  Upload CSV
                </button>
              </div>
            </div>

            <div className="flex flex-wrap items-end gap-2 border-t border-spr-border/70 pt-2.5">
              <div className="space-y-1">
                <label
                  htmlFor="vendor-bills-from-date"
                  className="block text-[11px] font-medium text-spr-text-secondary"
                >
                  From Date
                </label>
                <input
                  id="vendor-bills-from-date"
                  type="date"
                  value={billFromDate}
                  onChange={(e) => setBillFromDate(e.target.value)}
                  className="h-9 rounded-lg border border-spr-border bg-spr-subtle px-2.5 text-xs text-spr-text-primary"
                />
              </div>
              <div className="space-y-1">
                <label
                  htmlFor="vendor-bills-to-date"
                  className="block text-[11px] font-medium text-spr-text-secondary"
                >
                  To Date
                </label>
                <input
                  id="vendor-bills-to-date"
                  type="date"
                  value={billToDate}
                  onChange={(e) => setBillToDate(e.target.value)}
                  className="h-9 rounded-lg border border-spr-border bg-spr-subtle px-2.5 text-xs text-spr-text-primary"
                />
              </div>
              {(billFromDate || billToDate) && (
                <button
                  type="button"
                  onClick={() => {
                    setBillFromDate("");
                    setBillToDate("");
                  }}
                  className="h-9 rounded-lg border border-spr-border bg-spr-subtle px-2.5 text-xs font-medium text-spr-text-secondary hover:bg-spr-elevated hover:text-spr-text-primary"
                >
                  Clear Dates
                </button>
              )}
              {dateRangeInvalid && (
                <span className="text-xs font-medium text-spr-error">
                  From Date cannot be after To Date.
                </span>
              )}
            </div>
          </div>

          {filteredBills.length === 0 ? (
            <div className="rounded-2xl border border-spr-border bg-spr-surface p-6 text-sm text-spr-text-secondary">
              {board.bills.length > 0
                ? "No supplier bills match the selected date range."
                : 'No vendor bills or PO advances logged yet. Click "Add Supplier Bill / Advance" to match verified GRNs against a PO.'}
            </div>
          ) : (
            filteredBills.map((bill) => {
              const badge = BILL_STATUS_BADGE[bill.status];
              return (
                <article
                  key={bill.id}
                  className="rounded-2xl border border-spr-border bg-spr-surface p-5"
                >
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-semibold text-spr-accent">
                          {bill.bill_number}
                        </span>
                        <span className="rounded-full bg-spr-subtle px-2.5 py-0.5 text-[11px] font-medium">
                          {BILL_TYPE_LABELS[bill.bill_type]}
                        </span>
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${badge.className}`}
                        >
                          {badge.label}
                        </span>
                        {bill.is_overdue && (
                          <span className="inline-flex items-center gap-1 rounded-full bg-spr-error/15 px-2.5 py-0.5 text-[11px] font-medium text-spr-error">
                            <AlertTriangle className="h-3 w-3" />
                            Overdue
                          </span>
                        )}
                      </div>
                      <h3 className="mt-1 text-base font-semibold">
                        {bill.vendor_name} · {bill.po_number}
                      </h3>
                      <p className="text-xs text-spr-text-secondary">
                        Invoice #{bill.vendor_invoice_number} ·{" "}
                        {bill.material_name} · Bill Date: {bill.bill_date} · Due:{" "}
                        {bill.due_date}
                      </p>

                      {bill.grn_links.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {bill.grn_links.map((link) => (
                            <span
                              key={link.grn_id}
                              className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-[11px]"
                            >
                              <CheckCircle2 className="h-3 w-3 text-spr-success" />
                              {link.grn_number} ({link.billed_quantity}{" "}
                              {bill.material_unit} · Challan{" "}
                              {link.challan_number})
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      {bill.status === "pending_approval" && canApproveBills && (
                        <>
                          <button
                            type="button"
                            onClick={() => handleApproveBill(bill.id)}
                            className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-3 py-1.5 text-xs font-medium text-spr-text-inverse hover:bg-spr-accent-hover"
                          >
                            <ShieldCheck className="h-3.5 w-3.5" />
                            Approve
                          </button>
                          <button
                            type="button"
                            onClick={() => handleRejectBill(bill.id)}
                            className="rounded-xl border border-spr-error/40 bg-spr-error/10 px-3 py-1.5 text-xs font-medium text-spr-error"
                          >
                            Reject
                          </button>
                        </>
                      )}

                      {(bill.status === "approved" ||
                        bill.status === "partially_paid") && (
                        <button
                          type="button"
                          onClick={() => {
                            setPayBill(bill);
                            setPAmount(String(bill.balance_remaining));
                            setPRef("");
                            setPNotes("");
                            setModalError(null);
                            setModalMode("payment");
                          }}
                          className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-3 py-1.5 text-xs font-medium text-spr-text-inverse"
                        >
                          <Banknote className="h-3.5 w-3.5" />
                          Pay Supplier
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="mt-4 grid grid-cols-2 gap-3 rounded-xl bg-spr-subtle p-3 text-xs sm:grid-cols-6">
                    <div>
                      <span className="text-spr-text-muted">Base (+GST)</span>
                      <p className="font-mono font-semibold">
                        {formatINR(bill.base_amount + bill.gst_amount)}
                      </p>
                    </div>
                    <div>
                      <span className="text-spr-text-muted">TDS Deducted</span>
                      <p className="font-mono font-semibold">
                        {formatINR(bill.tds_deducted)}
                      </p>
                    </div>
                    <div>
                      <span className="text-spr-text-muted">
                        Short / Advance Cut
                      </span>
                      <p className="font-mono font-semibold">
                        {formatINR(
                          bill.debit_note_amount + bill.advance_adjusted
                        )}
                      </p>
                    </div>
                    <div>
                      <span className="text-spr-text-muted">Net Payable</span>
                      <p className="font-mono font-semibold">
                        {formatINR(bill.net_payable)}
                      </p>
                    </div>
                    <div>
                      <span className="text-spr-text-muted">Paid</span>
                      <p className="font-mono font-semibold text-spr-success">
                        {formatINR(bill.amount_paid)}
                      </p>
                    </div>
                    <div>
                      <span className="text-spr-text-muted">Balance Due</span>
                      <p className="font-mono font-semibold text-spr-warning">
                        {formatINR(bill.balance_remaining)}
                      </p>
                    </div>
                  </div>
                </article>
              );
            })
          )}
        </section>
        );
      })()}

      {board && activeTab === "payments" && (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          {board.payments.length === 0 ? (
            <p className="text-sm text-spr-text-secondary">
              No material vendor payouts recorded yet.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-spr-border">
              <table className="w-full text-left text-sm">
                <thead className="bg-spr-table-header text-[11px] font-bold uppercase tracking-wider text-spr-table-header-text">
                  <tr>
                    <th className="py-3 pl-4 pr-4">Payment #</th>
                    <th className="py-3 pr-4">Date</th>
                    <th className="py-3 pr-4">Vendor</th>
                    <th className="py-3 pr-4">Bill / Invoice #</th>
                    <th className="py-3 pr-4">Mode / Ref</th>
                    <th className="py-3 pr-4 text-right">Amount</th>
                    <th className="py-3 pr-4 text-right">Notify</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-spr-border/60">
                  {board.payments.map((p) => {
                    const sup = suppliers.find((s) => s.id === p.vendor_id);
                    return (
                      <tr key={p.id}>
                        <td className="py-3 pr-4 font-mono text-xs font-semibold text-spr-accent">
                          {p.payment_number}
                        </td>
                        <td className="py-3 pr-4 text-xs">{p.payment_date}</td>
                        <td className="py-3 pr-4">{p.vendor_name}</td>
                        <td className="py-3 pr-4 font-mono text-xs">
                          {p.bill_number} ({p.vendor_invoice_number})
                        </td>
                        <td className="py-3 pr-4 text-xs">
                          {modeLabel(p.payment_mode)}
                          {p.reference_number ? ` · ${p.reference_number}` : ""}
                        </td>
                        <td className="py-3 pr-4 text-right font-mono font-semibold text-spr-success">
                          {formatINR(p.amount_paid)}
                        </td>
                        <td className="py-3 text-right">
                          <button
                            type="button"
                            onClick={() =>
                              setNotifyPreset({
                                title: `Notify Vendor (${p.payment_number})`,
                                eventKey: "vendor_payment_disbursed",
                                projectId: p.project_id,
                                defaultMode: "user_whatsapp",
                                recipientName: p.vendor_name,
                                recipientPhone: sup?.phone ?? "",
                                recipientRole: "vendor",
                                referenceType: "vendor_payment",
                                referenceId: p.id,
                                initialMessage: `SPR Payment Remittance ${p.payment_number}: Paid ${formatINR(p.amount_paid)} via ${modeLabel(p.payment_mode)} for Invoice #${p.vendor_invoice_number} (Bill ${p.bill_number}).${p.reference_number ? ` Ref: ${p.reference_number}.` : ""}`,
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
      )}

      {activeTab === "directory" && (() => {
        const deactivatedCount = suppliers.filter((s) => !s.is_active).length;
        const visibleSuppliers = showDeactivated
          ? suppliers
          : suppliers.filter((s) => s.is_active);
        return (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold">Supplier List</h2>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={downloadingCsv}
                onClick={async () => {
                  setError(null);
                  setDownloadingCsv(true);
                  try {
                    await downloadBulkCsv("suppliers", false);
                  } catch (err) {
                    setError(
                      err instanceof ApiError
                        ? err.message
                        : "Failed to download suppliers CSV."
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
                  setImportModalKind("suppliers");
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
            </div>
          </div>
          {visibleSuppliers.length === 0 ? (
            <div className="rounded-xl border border-spr-border bg-spr-subtle p-6 text-center text-sm text-spr-text-secondary">
              {deactivatedCount > 0
                ? `All ${deactivatedCount} supplier(s) are currently deactivated.`
                : "No material suppliers added yet."}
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
            <div className="grid gap-3 md:grid-cols-2">
              {visibleSuppliers.map((s) => (
              <article
                key={s.id}
                className={`rounded-xl border border-spr-border bg-spr-subtle p-4 ${
                  s.is_active ? "" : "opacity-70"
                }`}
              >
                <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="font-semibold">{s.name}</h3>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                          s.is_active
                            ? "bg-spr-success/15 text-spr-success"
                            : "bg-spr-surface text-spr-text-muted"
                        }`}
                      >
                        {s.is_active ? "Active" : "Inactive"}
                      </span>
                    </div>
                    <p className="text-xs text-spr-text-muted">
                      {s.supplied_categories ?? "Material Supplier"} ·{" "}
                      {s.city} · Credit: Net {s.credit_terms_days} days
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5 sm:shrink-0">
                    <span className="font-mono text-xs text-spr-text-secondary">
                      {s.phone}
                    </span>
                    <button
                      type="button"
                      disabled={downloadingCsv}
                      onClick={async () => {
                        setDownloadingCsv(true);
                        setError(null);
                        try {
                          await downloadPartyLedgerCsv(
                            "vendors",
                            s.id,
                            s.name
                          );
                        } catch (err) {
                          setError(
                            err instanceof ApiError
                              ? err.message
                              : "Failed to download supplier ledger."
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
                      onClick={() => openEditSupplierModal(s)}
                      className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-surface px-2 py-1 text-[11px] font-medium text-spr-text-primary hover:bg-spr-elevated"
                    >
                      <Edit3 className="h-3 w-3" />
                      Edit
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleToggleSupplierActive(s)}
                      className="rounded-lg border border-spr-border bg-spr-surface px-2 py-1 text-[11px] font-medium text-spr-text-secondary hover:bg-spr-elevated"
                    >
                      {s.is_active ? "Deactivate" : "Activate"}
                    </button>
                  </div>
                </div>

                {s.agreed_rate_summary && (
                  <p className="mt-2 rounded-lg bg-spr-surface px-3 py-1.5 text-xs font-medium text-spr-accent">
                    Agreed Rates: {s.agreed_rate_summary}
                  </p>
                )}

                <div className="mt-3 grid grid-cols-2 gap-2 text-xs text-spr-text-secondary">
                  <div>PAN: {s.pan_number ?? "-"}</div>
                  <div>GSTIN: {s.gst_number ?? "-"}</div>
                  <div>Bank: {s.bank_name ?? "-"}</div>
                  <div>
                    A/C:{" "}
                    {s.bank_account_number
                      ? `${s.bank_account_number} (${s.bank_ifsc ?? ""})`
                      : "-"}
                  </div>
                </div>
              </article>
            ))}
            </div>
          )}
        </section>
        );
      })()}

      {/* Modals */}
      {modalMode && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="vendor-modal-title"
          className="fixed inset-0 z-50 flex items-end justify-center bg-spr-inverse/60 p-0 sm:items-center sm:p-4"
        >
          <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-2xl border border-spr-border bg-spr-surface p-6 sm:rounded-2xl">
            <div className="flex items-center justify-between">
              <h2 id="vendor-modal-title" className="text-lg font-semibold">
                {modalMode === "supplier"
                  ? editingSupplier
                    ? `Edit Supplier (${editingSupplier.name})`
                    : "Add Material Supplier"
                  : modalMode === "bill"
                    ? "Add Supplier Bill / Advance"
                    : `Pay Supplier (${payBill?.bill_number ?? ""})`}
              </h2>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => {
                  setModalMode(null);
                  setEditingSupplier(null);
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

            {modalMode === "supplier" && (
              <form onSubmit={handleSaveSupplier} className="mt-4 space-y-3">
                <input
                  type="text"
                  required
                  disabled={Boolean(editingSupplier)}
                  value={sName}
                  onChange={(e) => setSName(e.target.value)}
                  placeholder="Supplier / Company Name"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm disabled:opacity-60"
                />
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Phone *
                    </label>
                    <input
                      type="tel"
                      inputMode="numeric"
                      maxLength={14}
                      required
                      value={sPhone}
                      onChange={(e) =>
                        setSPhone(sanitizeIndianMobileInput(e.target.value))
                      }
                      placeholder="10-digit mobile *"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      <TermTooltip
                        term="credit_terms"
                        label="Payment Due (Days)"
                        align="right"
                      />
                    </label>
                    <input
                      type="number"
                      min={0}
                      max={365}
                      value={sCreditTerms}
                      onChange={(e) => setSCreditTerms(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="Credit Terms (Days)"
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <input
                    type="text"
                    value={sCategories}
                    onChange={(e) => setSCategories(e.target.value)}
                    placeholder="Supplied Categories (e.g. Cement, Steel)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="email"
                    value={sEmail}
                    onChange={(e) => setSEmail(e.target.value)}
                    placeholder="Email (optional)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-3">
                  <input
                    type="text"
                    value={sContact}
                    onChange={(e) => setSContact(e.target.value)}
                    placeholder="Contact Person"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="text"
                    maxLength={10}
                    value={sPan}
                    onChange={(e) => setSPan(e.target.value.toUpperCase())}
                    placeholder="PAN (e.g. ABCDE1234F)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm uppercase"
                  />
                  <input
                    type="text"
                    maxLength={15}
                    value={sGst}
                    onChange={(e) => setSGst(e.target.value.toUpperCase())}
                    placeholder="GSTIN (15-char)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm uppercase"
                  />
                </div>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-3">
                  <input
                    type="text"
                    value={sBankName}
                    onChange={(e) => setSBankName(e.target.value)}
                    placeholder="Bank Name"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="text"
                    value={sAccountNo}
                    onChange={(e) => setSAccountNo(e.target.value)}
                    placeholder="Account #"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="text"
                    maxLength={11}
                    value={sIfsc}
                    onChange={(e) => setSIfsc(e.target.value.toUpperCase())}
                    placeholder="IFSC (11-char)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm uppercase"
                  />
                </div>
                <input
                  type="text"
                  value={sRateSummary}
                  onChange={(e) => setSRateSummary(e.target.value)}
                  placeholder="Agreed rates (e.g. PPC ₹390/bag · TMT ₹63/kg)"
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
                        value={sOpeningBalance}
                        onChange={(e) => setSOpeningBalance(e.target.value)}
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
                        value={sOpeningDate}
                        onChange={(e) => setSOpeningDate(e.target.value)}
                        className="h-10 w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-sm"
                      />
                    </div>
                  </div>
                  <input
                    type="text"
                    value={sOpeningNotes}
                    onChange={(e) => setSOpeningNotes(e.target.value)}
                    placeholder="Opening balance note (e.g. B.Bal per supplier statement)"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-sm"
                  />
                </div>
                {editingSupplier && (
                  <label className="flex items-center gap-2 text-xs font-medium text-spr-text-secondary">
                    <input
                      type="checkbox"
                      checked={sActive}
                      onChange={(e) => setSActive(e.target.checked)}
                    />
                    Active supplier (available for Purchase Orders)
                  </label>
                )}
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  {editingSupplier
                    ? "Update Material Supplier"
                    : "Save Material Supplier"}
                </button>
              </form>
            )}

            {modalMode === "bill" && (
              <form onSubmit={handleCreateBill} className="mt-4 space-y-3">
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <select
                    value={bType}
                    onChange={(e) =>
                      setBType(e.target.value as VendorBillType)
                    }
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  >
                    <option value="invoice">Bill Against Order &amp; Gate Slip</option>
                    <option value="advance">Order Advance (PO)</option>
                  </select>
                  <select
                    required
                    value={bPoId}
                    onChange={(e) => {
                      setBPoId(e.target.value);
                      setGrnQtys({});
                    }}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  >
                    {activePos.map((po) => (
                      <option key={po.id} value={String(po.id)}>
                        {po.po_number} · {po.vendor_name}
                        {po.items && po.items.length > 1
                          ? ` (${po.items.length} items)`
                          : po.material_name
                            ? ` (${po.material_name})`
                            : ""}
                      </option>
                    ))}
                  </select>
                </div>

                {bType === "invoice" && (
                  <div className="space-y-2 rounded-xl border border-spr-border bg-spr-subtle p-3">
                    <p className="text-xs font-medium text-spr-text-secondary">
                      <TermTooltip
                        term="three_way_match"
                        label="Pick Approved Gate Slips for This Bill:"
                        align="left"
                      />
                    </p>
                    {grnsForSelectedPo.length === 0 ? (
                      <p className="text-xs text-spr-warning">
                        No Gate entries found for this order yet. Add and
                        approve a Gate entry first.
                      </p>
                    ) : (
                      grnsForSelectedPo.map((grn) => {
                        const isVerified =
                          grn.verification_status === "verified";
                        const canBill =
                          isVerified && grn.remaining_billable_quantity > 0;
                        const checked = grnQtys[grn.grn_id] !== undefined;
                        return (
                          <div
                            key={grn.grn_id}
                            className={`flex items-center justify-between gap-2 rounded-lg border border-spr-border bg-spr-surface p-2 text-xs ${
                              !canBill ? "opacity-60" : ""
                            }`}
                          >
                            <label className="flex items-center gap-2">
                              <input
                                type="checkbox"
                                disabled={!canBill}
                                checked={checked}
                                onChange={() =>
                                  toggleGrnSelection(
                                    grn.grn_id,
                                    grn.remaining_billable_quantity,
                                    grn.po_unit_rate
                                  )
                                }
                              />
                              <span>
                                <strong className="font-mono">
                                  {grn.grn_number}
                                </strong>{" "}
                                · {grn.material_name} ·{" "}
                                {GRN_STATUS_LABELS[grn.verification_status]} ·
                                Bal: {grn.remaining_billable_quantity}{" "}
                                {grn.material_unit} @ ₹
                                {grn.po_unit_rate.toLocaleString("en-IN")}
                              </span>
                            </label>
                            {checked && (
                              <input
                                type="number"
                                min={
                                  grn.remaining_billable_quantity < 1
                                    ? grn.remaining_billable_quantity
                                    : 1
                                }
                                max={grn.remaining_billable_quantity}
                                step="1"
                                value={grnQtys[grn.grn_id] ?? ""}
                                onChange={(e) =>
                                  updateGrnAllocationQty(
                                    grn.grn_id,
                                    e.target.value
                                  )
                                }
                                className="w-24 rounded-lg border border-spr-border bg-spr-subtle px-2 py-1 text-right font-mono text-xs"
                              />
                            )}
                          </div>
                        );
                      })
                    )}
                  </div>
                )}

                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <input
                    type="text"
                    required
                    value={bInvoiceNo}
                    onChange={(e) => setBInvoiceNo(e.target.value)}
                    placeholder="Vendor Invoice / Ref #"
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                  <input
                    type="date"
                    required
                    value={bDate}
                    onChange={(e) => setBDate(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>

                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Base Amount (₹) *
                    </label>
                    <input
                      type="number"
                      min={1}
                      step="0.01"
                      required
                      value={bBase}
                      onChange={(e) => setBBase(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="Base Amount ₹"
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      <TermTooltip term="gst" label="GST (₹)" align="right" />
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="0.01"
                      value={bGst}
                      onChange={(e) => setBGst(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="GST ₹"
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-3">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      <TermTooltip term="tds" label="TDS (₹)" align="left" />
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="0.01"
                      value={bTds}
                      onChange={(e) => setBTds(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="TDS ₹"
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      <TermTooltip
                        term="debit_note"
                        label="Damage / Short Cut (₹)"
                        align="center"
                      />
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="0.01"
                      value={bDebit}
                      onChange={(e) => setBDebit(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="Short / Damage ₹"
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
                      value={bAdvance}
                      onChange={(e) => setBAdvance(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="Minus Advance ₹"
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div className="flex items-center justify-between rounded-xl bg-spr-subtle px-3 py-2 text-xs">
                  <span className="text-spr-text-secondary">
                    Computed Net Payable
                  </span>
                  <span className="font-mono text-sm font-semibold">
                    {formatINR(billNetPreview)}
                  </span>
                </div>

                <input
                  type="text"
                  value={bNotes}
                  onChange={(e) => setBNotes(e.target.value)}
                  placeholder="Remarks (optional)"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />

                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  Submit for Owner Approval
                </button>
              </form>
            )}

            {modalMode === "payment" && payBill && (
              <form onSubmit={handleRecordPayment} className="mt-4 space-y-3">
                <p className="text-xs text-spr-text-secondary">
                  Paying{" "}
                  <span className="font-semibold">{payBill.vendor_name}</span>{" "}
                  · Balance due: {formatINR(payBill.balance_remaining)}
                </p>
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
                      UTR / Cheque #
                    </label>
                    <input
                      type="text"
                      value={pRef}
                      onChange={(e) => setPRef(e.target.value)}
                      placeholder="UTR / Cheque #"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <input
                  type="text"
                  value={pNotes}
                  onChange={(e) => setPNotes(e.target.value)}
                  placeholder="Payout remarks (optional)"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  Confirm Vendor Disbursement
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
      {importModalKind === "suppliers" && (
        <BulkCsvImportModal
          kind="suppliers"
          title="Upload Material Suppliers (CSV)"
          description="Upload suppliers in bulk with 10-digit Indian mobile numbers and optional PAN, GSTIN, credit terms, and bank details."
          onClose={() => setImportModalKind(null)}
          onImported={async () => {
            setSuppliers(await fetchSuppliers());
          }}
        />
      )}
      {importModalKind === "vendor_bills" && board && (
        <BulkCsvImportModal
          kind="vendor_bills"
          projectId={board.project_id}
          allowUpdateExisting={false}
          title="Upload Supplier Bills (CSV)"
          description="Bulk upload PO advances or 3-way matched supplier invoices (use grn_allocations as GRN-NUMBER:QTY separated by ';')."
          onClose={() => setImportModalKind(null)}
          onImported={async () => {
            await refreshAll(board.project_id);
          }}
        />
      )}
    </div>
  );
}

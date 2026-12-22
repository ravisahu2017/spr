"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import {
  AlertCircle,
  AlertTriangle,
  Camera,
  CheckCircle2,
  ClipboardList,
  Eye,
  FileCheck2,
  Loader2,
  Package,
  Plus,
  Receipt,
  Search,
  Send,
  ShoppingCart,
  Trash2,
  TrendingDown,
  Truck,
  X,
} from "lucide-react";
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
  approveGrnAndRaiseBill,
  createPurchaseOrder,
  fetchProjectInventoryBoard,
  logMaterialConsumption,
  recordGateGrn,
  upsertBoqBudget,
  verifyGrn,
} from "@/controllers/inventoryController";
import { fetchProjectDetail } from "@/controllers/projectController";
import {
  BuildingFloor,
  GoodsReceiptNoteItem,
  GRNVerificationStatus,
  MaterialItem,
  POStatus,
  ProjectInventoryBoard,
  ProjectSummary,
  UserRole,
  VendorContractor,
} from "@/models/models";
import { ApiError } from "@/utils/api";

const PUBLIC_API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const PO_BADGE: Record<POStatus, { label: string; className: string }> = {
  ordered: { label: "Ordered", className: "bg-spr-info/15 text-spr-info" },
  partially_received: {
    label: "Partial GRN",
    className: "bg-spr-warning/15 text-spr-warning",
  },
  received: {
    label: "Received",
    className: "bg-spr-success/15 text-spr-success",
  },
  cancelled: {
    label: "Cancelled",
    className: "bg-spr-error/15 text-spr-error",
  },
};

const GRN_BADGE: Record<
  GRNVerificationStatus,
  { label: string; className: string }
> = {
  pending_verification: {
    label: "Needs Check",
    className: "bg-spr-warning/15 text-spr-warning",
  },
  verified: {
    label: "Approved",
    className: "bg-spr-success/15 text-spr-success",
  },
  flagged: { label: "Short / Issue", className: "bg-spr-error/15 text-spr-error" },
};

type InventoryTab = "stock" | "pos" | "grns" | "consumption";

export function InventoryManagerClient({
  projects,
  materials,
  suppliers,
  initialBoard,
  initialFloors,
  userRole,
}: {
  projects: ProjectSummary[];
  materials: MaterialItem[];
  suppliers: VendorContractor[];
  initialBoard: ProjectInventoryBoard | null;
  initialFloors: BuildingFloor[];
  userRole: UserRole;
}) {
  const { activeProjectId } = useActiveProject();
  const lastProjectIdRef = useRef<number>(initialBoard?.project_id ?? 0);
  const poItemsEndRef = useRef<HTMLDivElement | null>(null);
  const [board, setBoard] = useState<ProjectInventoryBoard | null>(
    initialBoard
  );
  const [floors, setFloors] = useState<BuildingFloor[]>(initialFloors);
  const [activeTab, setActiveTab] = useState<InventoryTab>("stock");
  const [searchQuery, setSearchQuery] = useState("");
  const [loadingBoard, setLoadingBoard] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [bannerMsg, setBannerMsg] = useState<string | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);

  const [modalMode, setModalMode] = useState<
    null | "boq" | "po" | "grn" | "consumption"
  >(null);
  const [approveBillGrn, setApproveBillGrn] =
    useState<GoodsReceiptNoteItem | null>(null);
  const [abInvoiceNo, setAbInvoiceNo] = useState("");
  const [abBillDate, setAbBillDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [abBaseAmount, setAbBaseAmount] = useState("");
  const [abGstAmount, setAbGstAmount] = useState("0");
  const [abTdsAmount, setAbTdsAmount] = useState("0");
  const [abDebitAmount, setAbDebitAmount] = useState("0");
  const [abAdvanceAmount, setAbAdvanceAmount] = useState("0");
  const [abApproveNow, setAbApproveNow] = useState(true);
  const [abNotes, setAbNotes] = useState("");
  const [abPoRate, setAbPoRate] = useState<number | null>(null);
  const [abVendorName, setAbVendorName] = useState("");
  const [previewPhotoUrl, setPreviewPhotoUrl] = useState<string | null>(null);
  const [notifyPreset, setNotifyPreset] =
    useState<SendNotificationPreset | null>(null);
  const [saving, setSaving] = useState(false);

  const activeSuppliers = useMemo(
    () => suppliers.filter((s) => s.is_active),
    [suppliers]
  );

  // Form states
  const [matId, setMatId] = useState(() => String(materials[0]?.id ?? ""));
  const [estQty, setEstQty] = useState("500");
  const [estRate, setEstRate] = useState("400");
  const [reorderThreshold, setReorderThreshold] = useState("100");
  const [vendorId, setVendorId] = useState(() =>
    String(suppliers.find((s) => s.is_active)?.id ?? "")
  );
  const [poItems, setPoItems] = useState<
    Array<{
      rowId: string;
      materialId: string;
      orderedQty: string;
      unitRate: string;
    }>
  >(() => [
    {
      rowId: "row-1",
      materialId: String(materials[0]?.id ?? ""),
      orderedQty: "200",
      unitRate: "390",
    },
  ]);
  const [expectedDate, setExpectedDate] = useState("");
  const [poId, setPoId] = useState("");
  const [receivedQty, setReceivedQty] = useState("200");
  const [challanNo, setChallanNo] = useState("");
  const [vehicleNo, setVehicleNo] = useState("");
  const [challanFile, setChallanFile] = useState<File | null>(null);
  const [floorId, setFloorId] = useState("");
  const [consDate, setConsDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [consQty, setConsQty] = useState("25");
  const [notes, setNotes] = useState("");

  const canManageProcurement =
    userRole === "owner" ||
    userRole === "project_owner" ||
    userRole === "accounts_sales";
  const canApproveSupplierBill =
    userRole === "owner" || userRole === "project_owner";
  const canLogConsumption =
    userRole === "owner" ||
    userRole === "project_owner" ||
    userRole === "site_engineer";
  const showRates = userRole !== "site_engineer";

  const filteredStock = useMemo(() => {
    if (!board) return [];
    const q = searchQuery.trim().toLowerCase();
    if (!q) return board.stock_items;
    return board.stock_items.filter(
      (s) =>
        s.material_name.toLowerCase().includes(q) ||
        s.material_code.toLowerCase().includes(q) ||
        s.category.toLowerCase().includes(q)
    );
  }, [board, searchQuery]);

  const reloadProject = useCallback(async (projectId: number) => {
    const [nextBoard, detail] = await Promise.all([
      fetchProjectInventoryBoard(projectId),
      fetchProjectDetail(projectId),
    ]);
    setBoard(nextBoard);
    setFloors(detail.floors);
  }, []);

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
            : "Unable to load project inventory."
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

  useEffect(() => {
    if (!modalMode) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prevOverflow;
    };
  }, [modalMode]);

  const openModal = (mode: "boq" | "po" | "grn" | "consumption") => {
    setModalError(null);
    setNotes("");
    setChallanFile(null);
    if (mode === "po") {
      setPoItems([
        {
          rowId: `row-${Date.now()}`,
          materialId: String(materials[0]?.id ?? ""),
          orderedQty: "200",
          unitRate: "390",
        },
      ]);
      setExpectedDate("");
    }
    if (mode === "grn") {
      setPoId("");
      setMatId(String(materials[0]?.id ?? ""));
    }
    setModalMode(mode);
  };

  const addPoRow = () => {
    const usedIds = new Set(poItems.map((r) => r.materialId));
    const nextMat =
      materials.find((m) => !usedIds.has(String(m.id))) ?? materials[0];
    setPoItems((prev) => [
      ...prev,
      {
        rowId: `row-${Date.now()}-${prev.length + 1}`,
        materialId: String(nextMat?.id ?? ""),
        orderedQty: "100",
        unitRate: "0",
      },
    ]);
    requestAnimationFrame(() => {
      poItemsEndRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "nearest",
      });
    });
  };

  const removePoRow = (rowId: string) => {
    setPoItems((prev) =>
      prev.length > 1 ? prev.filter((r) => r.rowId !== rowId) : prev
    );
  };

  const updatePoRow = (
    rowId: string,
    patch: Partial<{
      materialId: string;
      orderedQty: string;
      unitRate: string;
    }>
  ) => {
    setPoItems((prev) =>
      prev.map((r) => (r.rowId === rowId ? { ...r, ...patch } : r))
    );
  };

  const poGrandTotal = useMemo(() => {
    return poItems.reduce(
      (sum, r) =>
        sum + (Number(r.orderedQty) || 0) * (Number(r.unitRate) || 0),
      0
    );
  }, [poItems]);

  const handleBoqSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board) return;
    setSaving(true);
    setModalError(null);
    try {
      await upsertBoqBudget(board.project_id, {
        material_id: Number(matId),
        estimated_quantity: Number(estQty),
        estimated_unit_rate: Number(estRate) || 0,
        low_stock_threshold: Number(reorderThreshold) || 0,
        notes: notes || null,
      });
      await reloadProject(board.project_id);
      setModalMode(null);
    } catch (err) {
      setModalError(err instanceof ApiError ? err.message : "Failed to save BOQ.");
    } finally {
      setSaving(false);
    }
  };

  const handlePoSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board) return;
    if (!vendorId) {
      setModalError("Select an active Vendor from the Vendors directory first.");
      return;
    }
    if (poItems.length === 0) {
      setModalError("Add at least one material line item.");
      return;
    }
    const chosenMatIds = poItems.map((r) => Number(r.materialId));
    if (new Set(chosenMatIds).size !== chosenMatIds.length) {
      setModalError(
        "Duplicate material found in line items. Combine quantities on one line."
      );
      return;
    }
    setSaving(true);
    setModalError(null);
    try {
      await createPurchaseOrder(board.project_id, {
        vendor_id: Number(vendorId),
        items: poItems.map((r) => ({
          material_id: Number(r.materialId),
          ordered_quantity: Number(r.orderedQty),
          unit_rate: Number(r.unitRate) || 0,
        })),
        expected_delivery_date: expectedDate || null,
        notes: notes || null,
      });
      await reloadProject(board.project_id);
      setModalMode(null);
      setActiveTab("pos");
    } catch (err) {
      setModalError(err instanceof ApiError ? err.message : "Failed to create PO.");
    } finally {
      setSaving(false);
    }
  };

  const handleGrnSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board || !challanFile) {
      setModalError("Delivery challan / weighbridge slip photo is mandatory.");
      return;
    }
    setSaving(true);
    setModalError(null);
    try {
      await recordGateGrn(board.project_id, {
        material_id: Number(matId),
        received_quantity: Number(receivedQty),
        challan_number: challanNo,
        vehicle_number: vehicleNo || undefined,
        purchase_order_id: poId ? Number(poId) : null,
        notes: notes || undefined,
        file: challanFile,
      });
      await reloadProject(board.project_id);
      setModalMode(null);
      setActiveTab("grns");
    } catch (err) {
      setModalError(err instanceof ApiError ? err.message : "Failed to record GRN.");
    } finally {
      setSaving(false);
    }
  };

  const handleConsumptionSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board) return;
    setSaving(true);
    setModalError(null);
    try {
      await logMaterialConsumption(board.project_id, {
        material_id: Number(matId),
        floor_id: floorId ? Number(floorId) : null,
        consumption_date: consDate,
        quantity_consumed: Number(consQty),
        purpose_notes: notes || null,
      });
      await reloadProject(board.project_id);
      setModalMode(null);
      setActiveTab("consumption");
    } catch (err) {
      setModalError(
        err instanceof ApiError ? err.message : "Failed to log consumption."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleVerifyGrn = async (
    grnId: number,
    status: GRNVerificationStatus
  ) => {
    if (!board) return;
    setError(null);
    setBannerMsg(null);
    try {
      await verifyGrn(grnId, status);
      await reloadProject(board.project_id);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to update GRN status."
      );
    }
  };

  const openApproveAndRaiseBillModal = (grn: GoodsReceiptNoteItem) => {
    if (!board) return;
    setModalError(null);
    setBannerMsg(null);
    const linkedPo = board.purchase_orders.find(
      (p) => p.id === grn.purchase_order_id
    );
    const matchedLine = linkedPo?.items?.find(
      (li) => li.material_id === grn.material_id
    );
    const rate = matchedLine?.unit_rate ?? linkedPo?.unit_rate ?? null;
    const prefilledBase =
      rate !== null && rate > 0
        ? Math.round(grn.received_quantity * rate * 100) / 100
        : 0;
    setAbPoRate(rate);
    setAbVendorName(linkedPo?.vendor_name ?? "Material Supplier");
    setAbInvoiceNo(grn.challan_number || "");
    setAbBillDate(new Date().toISOString().slice(0, 10));
    setAbBaseAmount(prefilledBase > 0 ? String(prefilledBase) : "");
    setAbGstAmount("0");
    setAbTdsAmount("0");
    setAbDebitAmount("0");
    setAbAdvanceAmount("0");
    setAbApproveNow(canApproveSupplierBill);
    setAbNotes(grn.notes ?? "");
    setApproveBillGrn(grn);
  };

  const handleApproveAndRaiseBillSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board || !approveBillGrn) return;
    const inv = abInvoiceNo.trim();
    if (inv.length < 2) {
      setModalError("Enter supplier invoice / challan number (min 2 chars).");
      return;
    }
    const base = Number(abBaseAmount);
    if (!Number.isFinite(base) || base <= 0) {
      setModalError("Base amount must be greater than zero.");
      return;
    }
    setSaving(true);
    setModalError(null);
    try {
      const res = await approveGrnAndRaiseBill(approveBillGrn.id, {
        vendor_invoice_number: inv,
        bill_date: abBillDate,
        base_amount: base,
        gst_amount: Number(abGstAmount) || 0,
        tds_deducted: Number(abTdsAmount) || 0,
        debit_note_amount: Number(abDebitAmount) || 0,
        advance_adjusted: Number(abAdvanceAmount) || 0,
        approve_bill_immediately: abApproveNow,
        notes: abNotes.trim() || null,
      });
      await reloadProject(board.project_id);
      setApproveBillGrn(null);
      setBannerMsg(
        `Approved ${res.grn.grn_number} and raised Supplier Bill ${res.bill_number} (₹${res.net_payable.toLocaleString("en-IN")} · ${res.bill_status === "approved" ? "Approved" : "Pending Approval"}).`
      );
    } catch (err) {
      setModalError(
        err instanceof ApiError
          ? err.message
          : "Unable to approve GRN and raise Supplier Bill."
      );
    } finally {
      setSaving(false);
    }
  };

  if (projects.length === 0 || !board) {
    return (
      <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center text-sm text-spr-text-secondary">
        Create a project first to manage BOQ budgets and site material stock.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-semibold">
            Site Material Stock &amp; Gate Entries
          </h1>
          <p className="text-sm text-spr-text-secondary">
            Material budget, orders (PO), truck gate slips with photo (GRN), and
            daily site usage.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {canManageProcurement && (
            <>
              <button
                type="button"
                onClick={() => openModal("boq")}
                className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs font-semibold text-spr-text-primary shadow-xs transition hover:bg-spr-subtle"
              >
                <Plus className="h-3.5 w-3.5 text-spr-accent" />
                Set Material Budget
              </button>
              <button
                type="button"
                onClick={() => openModal("po")}
                className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs font-semibold text-spr-text-primary shadow-xs transition hover:bg-spr-subtle"
              >
                <ShoppingCart className="h-3.5 w-3.5 text-spr-accent" />
                Order Material (PO)
              </button>
            </>
          )}
          <button
            type="button"
            onClick={() => openModal("grn")}
            className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-3.5 py-2 text-xs font-semibold text-spr-text-inverse shadow-xs transition hover:bg-spr-accent-hover"
          >
            <Camera className="h-3.5 w-3.5" />
            Material Received at Gate
          </button>
          {canLogConsumption && (
            <button
              type="button"
              onClick={() => openModal("consumption")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs font-semibold text-spr-text-primary shadow-xs transition hover:bg-spr-subtle"
            >
              <TrendingDown className="h-3.5 w-3.5 text-spr-accent" />
              Daily Material Used
            </button>
          )}
        </div>
      </div>

      {bannerMsg && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-spr-success/40 bg-spr-success/10 p-3 text-sm text-spr-success">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{bannerMsg}</span>
          </div>
          <Link
            href="/vendors"
            className="text-xs font-semibold underline hover:opacity-80"
          >
            View in Material Suppliers →
          </Link>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* KPI Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          variant="tint-indigo"
          size="sm"
          label={
            <TermTooltip
              term="kpi_materials_tracked"
              label="Materials Tracked"
              align="left"
            />
          }
          value={board.total_materials_tracked}
          icon={<Package className="h-4 w-4" />}
        />
        <KpiCard
          variant={board.low_stock_alerts_count > 0 ? "tint-warning" : "tint-success"}
          size="sm"
          label={
            <TermTooltip
              term="kpi_low_stock"
              label="Low Stock"
              align="left"
            />
          }
          value={board.low_stock_alerts_count}
          icon={<AlertTriangle className="h-4 w-4" />}
        />
        <KpiCard
          variant={board.boq_overrun_alerts_count > 0 ? "tint-error" : "tint-success"}
          size="sm"
          label={
            <TermTooltip
              term="kpi_over_budget"
              label="Over Budget"
              align="right"
            />
          }
          value={board.boq_overrun_alerts_count}
          icon={<AlertCircle className="h-4 w-4" />}
        />
        <KpiCard
          variant={board.pending_grns_count > 0 ? "solid-terracotta" : "tint-indigo"}
          size="sm"
          label={
            <TermTooltip
              term="kpi_gate_entries_check"
              label="Gate Entries to Check"
              align="right"
            />
          }
          value={board.pending_grns_count}
          icon={<Truck className="h-4 w-4" />}
        />
      </div>

      {/* Section View Tabs */}
      <UnderlineTabs
        ariaLabel="Inventory sections"
        activeId={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "stock", label: "Live Stock & Budget", icon: Package },
          {
            id: "pos",
            label: "Material Orders (PO)",
            icon: ShoppingCart,
            count: board.purchase_orders.length,
          },
          {
            id: "grns",
            label: "Gate Received (GRN)",
            icon: Truck,
            count: board.grns.length,
          },
          { id: "consumption", label: "Daily Usage", icon: ClipboardList },
        ]}
      />

      {loadingBoard ? (
        <div className="flex items-center gap-2 rounded-2xl border border-spr-border bg-spr-surface p-8 text-sm text-spr-text-muted">
          <Loader2 className="h-4 w-4 animate-spin" />
          Loading site material stock...
        </div>
      ) : activeTab === "stock" ? (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="text-base font-semibold">
                <TermTooltip
                  term="boq"
                  label="Live Stock vs. Budget"
                  align="left"
                />
              </h2>
              <ManageMasterLink
                tab="materials"
                isOwner={userRole === "owner"}
                label="Edit materials"
              />
            </div>
            <div className="relative w-full sm:w-72">
              <Search className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-spr-text-muted" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search material..."
                className="w-full rounded-xl border border-spr-border bg-spr-subtle py-2 pr-3 pl-8 text-xs"
              />
            </div>
          </div>

          {filteredStock.length === 0 ? (
            <p className="py-6 text-center text-sm text-spr-text-muted">
              No material budget or stock entries added yet.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-spr-border">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="bg-spr-table-header text-[11px] font-bold uppercase tracking-wider text-spr-table-header-text">
                    <th className="py-3 pl-4 pr-4">Material</th>
                    <th className="py-3 pr-4">
                      <TermTooltip term="boq" label="BOQ Est." align="left" />
                    </th>
                    <th className="py-3 pr-4">Ordered</th>
                    <th className="py-3 pr-4">
                      <TermTooltip term="grn" label="Total GRN" align="left" />
                    </th>
                    <th className="py-3 pr-4">Consumed</th>
                    <th className="py-3 pr-4">Live Stock</th>
                    {showRates && (
                      <th className="py-3 pr-4">
                        <TermTooltip
                          term="boq"
                          label="BOQ Budget"
                          align="left"
                        />
                      </th>
                    )}
                    <th className="py-3 pr-4">Alerts</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-spr-border">
                  {filteredStock.map((item) => (
                    <tr key={item.material_id} className="hover:bg-spr-subtle/50">
                      <td className="py-3 pl-4 pr-4">
                        <p className="font-semibold">{item.material_name}</p>
                        <p className="font-mono text-[11px] text-spr-text-muted">
                          {item.material_code} · {item.category}
                        </p>
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs tabular-nums">
                        {item.boq_estimated_qty} {item.unit}
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs tabular-nums">
                        {item.total_ordered_qty} {item.unit}
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs tabular-nums">
                        {item.total_grn_qty} {item.unit}
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs tabular-nums">
                        {item.total_consumed_qty} {item.unit}
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs font-bold tabular-nums text-spr-text-primary">
                        {item.live_stock_qty} {item.unit}
                      </td>
                      {showRates && (
                        <td className="py-3 pr-4 font-mono text-xs font-bold tabular-nums text-spr-text-primary">
                          {item.estimated_budget_amount !== null
                            ? `₹${item.estimated_budget_amount.toLocaleString("en-IN")}`
                            : "-"}
                        </td>
                      )}
                      <td className="py-3 pr-4">
                        <div className="flex flex-wrap gap-1.5">
                          {item.is_low_stock && (
                            <span className="inline-flex items-center gap-1 rounded-full bg-spr-warning/15 px-2 py-0.5 text-[11px] font-medium text-spr-warning">
                              <AlertTriangle className="h-3 w-3" />
                              Low Stock (≤{item.low_stock_threshold})
                            </span>
                          )}
                          {item.is_boq_overrun && (
                            <span className="inline-flex items-center gap-1 rounded-full bg-spr-error/15 px-2 py-0.5 text-[11px] font-medium text-spr-error">
                              BOQ Overrun
                            </span>
                          )}
                          {!item.is_low_stock && !item.is_boq_overrun && (
                            <span className="rounded-full bg-spr-success/15 px-2 py-0.5 text-[11px] font-medium text-spr-success">
                              Healthy
                            </span>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      ) : activeTab === "pos" ? (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <h2 className="mb-4 text-base font-semibold">
            <TermTooltip term="po" label="Purchase Orders" align="left" />
          </h2>
          {board.purchase_orders.length === 0 ? (
            <p className="py-6 text-center text-sm text-spr-text-muted">
              No Purchase Orders raised yet.
            </p>
          ) : (
            <div className="overflow-x-auto rounded-xl border border-spr-border">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="bg-spr-table-header text-[11px] font-bold uppercase tracking-wider text-spr-table-header-text">
                    <th className="py-3 pl-4 pr-4">
                      <TermTooltip term="po" label="PO #" align="left" />
                    </th>
                    <th className="py-3 pr-4">Material</th>
                    <th className="py-3 pr-4">Vendor</th>
                    <th className="py-3 pr-4">Ordered Qty</th>
                    {showRates && <th className="py-3 pr-4">Rate</th>}
                    <th className="py-3 pr-4">Status</th>
                    <th className="py-3 pr-4 text-right">Notify</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-spr-border">
                  {board.purchase_orders.map((po) => {
                    const badge = PO_BADGE[po.status];
                    const sup = suppliers.find((s) => s.id === po.vendor_id);
                    const lines =
                      po.items && po.items.length > 0
                        ? po.items
                        : [
                            {
                              id: po.id,
                              material_id: po.material_id,
                              material_name: po.material_name,
                              material_unit: po.material_unit,
                              ordered_quantity: po.ordered_quantity,
                              received_quantity: 0,
                              unit_rate: po.unit_rate,
                              line_total:
                                po.unit_rate !== null
                                  ? po.ordered_quantity * po.unit_rate
                                  : null,
                            },
                          ];
                    const itemSummary = lines
                      .map(
                        (li) =>
                          `${li.material_name} - ${li.ordered_quantity} ${li.material_unit}`
                      )
                      .join(", ");
                    return (
                      <tr key={po.id} className="align-top">
                        <td className="py-3 pr-4 font-mono text-xs font-semibold">
                          {po.po_number}
                          {lines.length > 1 && (
                            <span className="mt-1 block text-[10px] font-normal text-spr-text-muted">
                              {lines.length} items
                            </span>
                          )}
                        </td>
                        <td className="py-3 pr-4">
                          <div className="space-y-1">
                            {lines.map((li) => (
                              <div key={li.id} className="text-xs font-medium">
                                {li.material_name}
                              </div>
                            ))}
                          </div>
                        </td>
                        <td className="py-3 pr-4 text-spr-text-secondary">
                          {po.vendor_name}
                        </td>
                        <td className="py-3 pr-4 font-mono text-xs">
                          <div className="space-y-1">
                            {lines.map((li) => (
                              <div key={li.id}>
                                {li.ordered_quantity} {li.material_unit}
                                {li.received_quantity > 0 && (
                                  <span className="ml-1 text-[10px] text-spr-text-muted">
                                    (Rec: {li.received_quantity})
                                  </span>
                                )}
                              </div>
                            ))}
                          </div>
                        </td>
                        {showRates && (
                          <td className="py-3 pr-4 font-mono text-xs">
                            <div className="space-y-1">
                              {lines.map((li) => (
                                <div key={li.id}>
                                  {li.unit_rate !== null
                                    ? `₹${li.unit_rate.toLocaleString("en-IN")}`
                                    : "-"}
                                </div>
                              ))}
                              {po.total_amount !== null && lines.length > 1 && (
                                <div className="border-t border-spr-border/60 pt-1 text-[11px] font-semibold text-spr-text-primary">
                                  Total: ₹
                                  {po.total_amount.toLocaleString("en-IN")}
                                </div>
                              )}
                            </div>
                          </td>
                        )}
                        <td className="py-3 pr-4">
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${badge.className}`}
                          >
                            {badge.label}
                          </span>
                        </td>
                        <td className="py-3 text-right">
                          <button
                            type="button"
                            onClick={() =>
                              setNotifyPreset({
                                title: `Notify Vendor (${po.po_number})`,
                                eventKey: "po_raised",
                                projectId: po.project_id,
                                defaultMode: "user_whatsapp",
                                recipientName: po.vendor_name,
                                recipientPhone: sup?.phone ?? "",
                                recipientRole: "vendor",
                                referenceType: "purchase_order",
                                referenceId: po.id,
                                initialMessage: `SPR Infra Homes PO ${po.po_number} (${board.project_name}): ${itemSummary}.${po.expected_delivery_date ? ` Expected delivery: ${po.expected_delivery_date}.` : ""}`,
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
      ) : activeTab === "grns" ? (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <h2 className="mb-4 text-base font-semibold">
            <TermTooltip
              term="grn"
              label="Material Received at Gate (GRN)"
              align="left"
            />
          </h2>
          {board.grns.length === 0 ? (
            <p className="py-6 text-center text-sm text-spr-text-muted">
              No gate material entries yet.
            </p>
          ) : (
            <div className="space-y-3">
              {board.grns.map((grn) => {
                const badge = GRN_BADGE[grn.verification_status];
                return (
                  <div
                    key={grn.id}
                    className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-spr-border bg-spr-subtle p-4"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-xs font-semibold">
                          {grn.grn_number}
                        </span>
                        {grn.po_number && (
                          <span className="rounded bg-spr-surface px-2 py-0.5 font-mono text-[11px] text-spr-text-muted">
                            {grn.po_number}
                          </span>
                        )}
                        <span
                          className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${badge.className}`}
                        >
                          {badge.label}
                        </span>
                      </div>
                      <p className="text-sm font-semibold">
                        {grn.material_name} · {grn.received_quantity}{" "}
                        {grn.material_unit}
                      </p>
                      <p className="text-xs text-spr-text-muted">
                        Challan: {grn.challan_number}
                        {grn.vehicle_number
                          ? ` · Vehicle: ${grn.vehicle_number}`
                          : ""}{" "}
                        · By {grn.received_by_name}
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() =>
                          setPreviewPhotoUrl(
                            `${PUBLIC_API_URL}${grn.challan_photo_url}`
                          )
                        }
                        className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3 py-1.5 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                      >
                        <Eye className="h-3.5 w-3.5 text-spr-accent" />
                        Challan Slip
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          setNotifyPreset({
                            title: `Notify Team (${grn.grn_number})`,
                            eventKey:
                              grn.verification_status === "flagged"
                                ? "grn_flagged"
                                : "gate_grn_recorded",
                            projectId: grn.project_id,
                            defaultMode: "user_whatsapp",
                            isInternal: true,
                            defaultTargetRole: "project_owner",
                            recipientName:
                              grn.verification_status === "flagged"
                                ? "Project Owner / Owner"
                                : "Accounts / Project Owner",
                            recipientPhone: "",
                            referenceType: "grn",
                            referenceId: grn.id,
                              initialMessage:
                              grn.verification_status === "flagged"
                                ? `Gate Issue (${board.project_name}): ${grn.grn_number} for ${grn.material_name} (Slip #${grn.challan_number}) has a short/wrong material issue. Please check.`
                                : `Material Received ${grn.grn_number} (${board.project_name}): Received ${grn.received_quantity} ${grn.material_unit} of ${grn.material_name} (Slip #${grn.challan_number}). Please check photo and approve in Site Material & Stock.`,
                          })
                        }
                        className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3 py-1.5 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                      >
                        <Send className="h-3.5 w-3.5 text-spr-accent" />
                        Notify
                      </button>

                      {canManageProcurement &&
                        grn.verification_status === "pending_verification" && (
                          <>
                            {grn.purchase_order_id ? (
                              <>
                                <button
                                  type="button"
                                  onClick={() =>
                                    openApproveAndRaiseBillModal(grn)
                                  }
                                  className="inline-flex items-center gap-1.5 rounded-xl bg-spr-success px-3 py-1.5 text-xs font-semibold text-spr-text-inverse shadow-xs transition hover:opacity-90"
                                >
                                  <Receipt className="h-3.5 w-3.5" />
                                  Approve &amp; Raise Bill
                                </button>
                                <button
                                  type="button"
                                  onClick={() =>
                                    void handleVerifyGrn(grn.id, "verified")
                                  }
                                  className="inline-flex items-center gap-1 rounded-xl border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs font-medium text-spr-text-secondary hover:bg-spr-elevated hover:text-spr-text-primary"
                                >
                                  <FileCheck2 className="h-3.5 w-3.5 text-spr-success" />
                                  Approve Only
                                </button>
                              </>
                            ) : (
                              <button
                                type="button"
                                onClick={() =>
                                  void handleVerifyGrn(grn.id, "verified")
                                }
                                className="inline-flex items-center gap-1 rounded-xl bg-spr-success px-3 py-1.5 text-xs font-medium text-spr-text-inverse"
                              >
                                <FileCheck2 className="h-3.5 w-3.5" />
                                Approve
                              </button>
                            )}
                            <button
                              type="button"
                              onClick={() =>
                                void handleVerifyGrn(grn.id, "flagged")
                              }
                              className="rounded-xl border border-spr-error/40 bg-spr-error/10 px-3 py-1.5 text-xs font-medium text-spr-error"
                            >
                              Report Issue
                            </button>
                          </>
                        )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      ) : (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
          <h2 className="mb-4 text-base font-semibold">
            Daily Site Material Consumption
          </h2>
          {board.recent_consumptions.length === 0 ? (
            <p className="py-6 text-center text-sm text-spr-text-muted">
              No daily consumption logged yet.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-spr-border text-xs uppercase text-spr-text-muted">
                    <th className="py-2.5 pr-4">Date</th>
                    <th className="py-2.5 pr-4">Material</th>
                    <th className="py-2.5 pr-4">Floor</th>
                    <th className="py-2.5 pr-4">Quantity</th>
                    <th className="py-2.5 pr-4">Logged By</th>
                    <th className="py-2.5">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-spr-border">
                  {board.recent_consumptions.map((c) => (
                    <tr key={c.id}>
                      <td className="py-3 pr-4 font-mono text-xs">
                        {c.consumption_date}
                      </td>
                      <td className="py-3 pr-4 font-medium">
                        {c.material_name}
                      </td>
                      <td className="py-3 pr-4 text-xs text-spr-text-secondary">
                        {c.floor_name ?? "Project-Wide"}
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs font-semibold">
                        {c.quantity_consumed} {c.material_unit}
                      </td>
                      <td className="py-3 pr-4 text-xs">{c.logged_by_name}</td>
                      <td className="py-3 text-xs text-spr-text-muted">
                        {c.purpose_notes ?? "-"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* Action Modals */}
      {modalMode && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="inventory-modal-title"
          className="fixed inset-0 z-50 flex items-end justify-center bg-spr-inverse/60 p-0 sm:items-center sm:p-4"
        >
          <div
            className={`flex max-h-[90dvh] w-full flex-col overflow-hidden rounded-t-2xl border border-spr-border bg-spr-surface shadow-xl sm:max-h-[88dvh] sm:rounded-2xl ${
              modalMode === "po" ? "sm:max-w-2xl" : "sm:max-w-lg"
            }`}
          >
            <div className="flex shrink-0 items-center justify-between border-b border-spr-border px-4 py-3.5 sm:px-6 sm:py-4">
              <h2 id="inventory-modal-title" className="text-base font-semibold sm:text-lg">
                {modalMode === "boq"
                  ? "Set Material Budget (BOQ)"
                  : modalMode === "po"
                    ? "Order Material (PO)"
                    : modalMode === "grn"
                      ? "Material Received at Gate (GRN)"
                      : "Log Daily Material Used"}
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

            {modalError && (
              <div className="mx-4 mt-3 flex shrink-0 items-center gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error sm:mx-6">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{modalError}</span>
              </div>
            )}

            {modalMode === "boq" && (
              <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 py-4 pb-[calc(1rem+env(safe-area-inset-bottom))] sm:px-6 sm:py-5">
                <form onSubmit={handleBoqSubmit} className="space-y-3">
                <div className="space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Material *
                    </label>
                    <ManageMasterLink
                      tab="materials"
                      isOwner={userRole === "owner"}
                    />
                  </div>
                  <select
                    value={matId}
                    onChange={(e) => setMatId(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  >
                    {materials.map((m) => (
                      <option key={m.id} value={String(m.id)}>
                        {m.name} ({m.unit})
                      </option>
                    ))}
                  </select>
                  {(() => {
                    const selectedMat = materials.find(
                      (m) => String(m.id) === matId
                    );
                    if (
                      !showRates ||
                      !selectedMat ||
                      selectedMat.reference_unit_price === null ||
                      selectedMat.reference_unit_price === undefined
                    ) {
                      return null;
                    }
                    return (
                      <div className="flex items-center justify-between gap-2 rounded-lg bg-spr-subtle/70 px-2.5 py-1 text-[11px] text-spr-text-secondary">
                        <span>
                          Ref. price:{" "}
                          <strong className="font-mono text-spr-text-primary">
                            ₹
                            {selectedMat.reference_unit_price.toLocaleString(
                              "en-IN"
                            )}
                            /{selectedMat.unit}
                          </strong>{" "}
                          (estimate only)
                        </span>
                        <button
                          type="button"
                          onClick={() =>
                            setEstRate(String(selectedMat.reference_unit_price))
                          }
                          className="font-semibold text-spr-accent hover:underline"
                        >
                          Use rate
                        </button>
                      </div>
                    );
                  })()}
                </div>
                <div className="grid grid-cols-3 gap-2">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Est. Qty *
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="1"
                      required
                      value={estQty}
                      onChange={(e) => setEstQty(e.target.value)}
                      placeholder="Est. Qty"
                      className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Est. Rate (₹)
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="0.01"
                      value={estRate}
                      onChange={(e) => setEstRate(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="Rate ₹"
                      className="no-spinner w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Min Stock Alert
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="1"
                      value={reorderThreshold}
                      onChange={(e) => setReorderThreshold(e.target.value)}
                      placeholder="Min Alert"
                      className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <input
                  type="text"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="BOQ notes (optional)"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  Save Material Budget
                </button>
                </form>
              </div>
            )}

            {modalMode === "po" && (
              <form
                onSubmit={handlePoSubmit}
                className="flex min-h-0 flex-1 flex-col overflow-hidden"
              >
                <div className="min-h-0 flex-1 space-y-3 overflow-y-auto overscroll-contain px-4 py-4 sm:px-6">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Material Vendor *
                    </label>
                    <select
                      required
                      value={vendorId}
                      onChange={(e) => setVendorId(e.target.value)}
                      className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    >
                      <option value="">Select Material Vendor</option>
                      {activeSuppliers.map((s) => (
                        <option key={s.id} value={String(s.id)}>
                          {s.name}
                          {s.supplied_categories
                            ? ` · ${s.supplied_categories}`
                            : ""}
                        </option>
                      ))}
                    </select>
                    {activeSuppliers.length === 0 && (
                      <p className="text-xs text-spr-warning">
                        No active material suppliers found. Add one in the
                        Vendors tab first.
                      </p>
                    )}
                  </div>

                  <div className="rounded-xl border border-spr-border bg-spr-page/50">
                    <div className="sticky top-0 z-10 flex items-center justify-between gap-2 rounded-t-xl border-b border-spr-border bg-spr-elevated/95 px-3 py-2 backdrop-blur-sm">
                      <div className="flex flex-wrap items-center gap-2.5">
                        <span className="text-xs font-semibold text-spr-text-primary">
                          PO Line Items ({poItems.length})
                        </span>
                        <ManageMasterLink
                          tab="materials"
                          isOwner={userRole === "owner"}
                          label="Edit materials"
                        />
                      </div>
                      <button
                        type="button"
                        onClick={addPoRow}
                        className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1 text-xs font-medium text-spr-accent hover:bg-spr-elevated"
                      >
                        <Plus className="h-3.5 w-3.5" />
                        Add Item
                      </button>
                    </div>

                    <div className="space-y-2.5 p-3">
                      {poItems.map((row, idx) => {
                        const lineVal =
                          (Number(row.orderedQty) || 0) *
                          (Number(row.unitRate) || 0);
                        const rowMat = materials.find(
                          (m) => String(m.id) === row.materialId
                        );
                        return (
                          <div
                            key={row.rowId}
                            className="space-y-2 rounded-xl border border-spr-border bg-spr-surface p-2.5"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="text-[11px] font-medium text-spr-text-muted">
                                  Item #{idx + 1}
                                </span>
                                {showRates &&
                                  rowMat &&
                                  rowMat.reference_unit_price !== null &&
                                  rowMat.reference_unit_price !== undefined && (
                                    <button
                                      type="button"
                                      onClick={() =>
                                        updatePoRow(row.rowId, {
                                          unitRate: String(
                                            rowMat.reference_unit_price
                                          ),
                                        })
                                      }
                                      className="rounded-md bg-spr-subtle px-1.5 py-0.5 font-mono text-[10px] font-medium text-spr-text-secondary transition hover:bg-spr-accent/15 hover:text-spr-accent"
                                      title="Click to fill Unit Rate with reference estimate"
                                    >
                                      Ref: ₹
                                      {rowMat.reference_unit_price.toLocaleString(
                                        "en-IN"
                                      )}
                                      /{rowMat.unit}
                                    </button>
                                  )}
                              </div>
                              <div className="flex items-center gap-2">
                                <span className="font-mono text-[11px] font-semibold text-spr-text-secondary">
                                  ₹{lineVal.toLocaleString("en-IN")}
                                </span>
                                {poItems.length > 1 && (
                                  <button
                                    type="button"
                                    aria-label={`Remove item ${idx + 1}`}
                                    onClick={() => removePoRow(row.rowId)}
                                    className="rounded-md border border-spr-error/30 bg-spr-error/10 p-1 text-spr-error hover:bg-spr-error/20"
                                  >
                                    <Trash2 className="h-3 w-3" />
                                  </button>
                                )}
                              </div>
                            </div>
                            <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-12">
                              <div className="space-y-1 sm:col-span-6">
                                <label className="block text-[11px] font-medium text-spr-text-secondary">
                                  Material *
                                </label>
                                <select
                                  value={row.materialId}
                                  onChange={(e) =>
                                    updatePoRow(row.rowId, {
                                      materialId: e.target.value,
                                    })
                                  }
                                  className="h-9 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-1.5 text-xs"
                                >
                                  {materials.map((m) => (
                                    <option key={m.id} value={String(m.id)}>
                                      {m.name} ({m.unit})
                                    </option>
                                  ))}
                                </select>
                              </div>
                              <div className="grid grid-cols-2 items-end gap-2 sm:col-span-6">
                                <div className="space-y-1">
                                  <label className="block text-[11px] font-medium text-spr-text-secondary">
                                    Order Qty *
                                  </label>
                                  <input
                                    type="number"
                                    min={1}
                                    step="1"
                                    required
                                    value={row.orderedQty}
                                    onChange={(e) =>
                                      updatePoRow(row.rowId, {
                                        orderedQty: e.target.value,
                                      })
                                    }
                                    placeholder="Qty"
                                    className="h-9 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-1.5 text-xs"
                                  />
                                </div>
                                <div className="space-y-1">
                                  <label className="block text-[11px] font-medium text-spr-text-secondary">
                                    Unit Rate (₹)
                                  </label>
                                  <input
                                    type="number"
                                    min={0}
                                    step="0.01"
                                    value={row.unitRate}
                                    onChange={(e) =>
                                      updatePoRow(row.rowId, {
                                        unitRate: e.target.value,
                                      })
                                    }
                                    onWheel={(e) => e.currentTarget.blur()}
                                    placeholder="Rate ₹"
                                    className="no-spinner h-9 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-1.5 text-xs"
                                  />
                                </div>
                              </div>
                            </div>
                          </div>
                        );
                      })}
                      <div ref={poItemsEndRef} />
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    <div className="space-y-1">
                      <label className="block text-[11px] font-medium text-spr-text-secondary">
                        Expected Delivery
                      </label>
                      <input
                        type="date"
                        value={expectedDate}
                        onChange={(e) => setExpectedDate(e.target.value)}
                        className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                      />
                    </div>
                    <div className="space-y-1">
                      <label className="block text-[11px] font-medium text-spr-text-secondary">
                        Remarks
                      </label>
                      <input
                        type="text"
                        value={notes}
                        onChange={(e) => setNotes(e.target.value)}
                        placeholder="Optional"
                        className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                      />
                    </div>
                  </div>
                </div>

                <div className="shrink-0 space-y-2.5 border-t border-spr-border bg-spr-surface px-4 pt-3 pb-[calc(0.875rem+env(safe-area-inset-bottom))] sm:px-6 sm:py-4">
                  <div className="flex items-center justify-between rounded-lg bg-spr-subtle px-3 py-1.5 text-xs">
                    <span className="font-medium text-spr-text-secondary">
                      PO Grand Total ({poItems.length}{" "}
                      {poItems.length === 1 ? "Item" : "Items"})
                    </span>
                    <span className="font-mono text-sm font-semibold text-spr-text-primary">
                      ₹{poGrandTotal.toLocaleString("en-IN")}
                    </span>
                  </div>
                  <button
                    type="submit"
                    disabled={saving}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                  >
                    {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                    Issue Purchase Order ({poItems.length}{" "}
                    {poItems.length === 1 ? "Item" : "Items"})
                  </button>
                </div>
              </form>
            )}

            {modalMode === "grn" && (
              <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 py-4 pb-[calc(1rem+env(safe-area-inset-bottom))] sm:px-6 sm:py-5">
                <form onSubmit={handleGrnSubmit} className="space-y-3">
                <select
                  value={poId}
                  onChange={(e) => {
                    const selectedPoId = e.target.value;
                    setPoId(selectedPoId);
                    const matched = board.purchase_orders.find(
                      (p) => String(p.id) === selectedPoId
                    );
                    if (matched) {
                      const nextItem =
                        matched.items?.find(
                          (it) => it.received_quantity < it.ordered_quantity
                        ) ?? matched.items?.[0];
                      setMatId(
                        String(nextItem ? nextItem.material_id : matched.material_id)
                      );
                    }
                  }}
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                >
                  <option value="">Direct Gate Receipt (No PO Link)</option>
                  {board.purchase_orders
                    .filter((p) => p.status !== "cancelled")
                    .map((p) => (
                      <option key={p.id} value={String(p.id)}>
                        {p.po_number} · {p.vendor_name} ·{" "}
                        {p.items && p.items.length > 1
                          ? `${p.items.length} items`
                          : `${p.material_name} (${p.ordered_quantity} ${p.material_unit})`}
                      </option>
                    ))}
                </select>
                <div className="space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Material *
                    </label>
                    <ManageMasterLink
                      tab="materials"
                      isOwner={userRole === "owner"}
                    />
                  </div>
                  <select
                    value={matId}
                    onChange={(e) => setMatId(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  >
                    {(() => {
                      const linkedPo = board.purchase_orders.find(
                        (p) => String(p.id) === poId
                      );
                      if (linkedPo) {
                        const poLines =
                          linkedPo.items && linkedPo.items.length > 0
                            ? linkedPo.items
                            : [
                                {
                                  id: linkedPo.id,
                                  material_id: linkedPo.material_id,
                                  material_name: linkedPo.material_name,
                                  material_unit: linkedPo.material_unit,
                                  ordered_quantity: linkedPo.ordered_quantity,
                                  received_quantity: 0,
                                  unit_rate: linkedPo.unit_rate,
                                  line_total: null,
                                },
                              ];
                        return poLines.map((li) => (
                          <option key={li.material_id} value={String(li.material_id)}>
                            {li.material_name} ({li.material_unit}) — Ordered:{" "}
                            {li.ordered_quantity} · Recv: {li.received_quantity}
                          </option>
                        ));
                      }
                      return materials.map((m) => (
                        <option key={m.id} value={String(m.id)}>
                          {m.name} ({m.unit})
                        </option>
                      ));
                    })()}
                  </select>
                </div>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-3">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Received Qty *
                    </label>
                    <input
                      type="number"
                      min={1}
                      step="1"
                      required
                      value={receivedQty}
                      onChange={(e) => setReceivedQty(e.target.value)}
                      placeholder="Recv Qty"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      <TermTooltip
                        term="challan"
                        label="Challan # *"
                        align="center"
                      />
                    </label>
                    <input
                      type="text"
                      required
                      value={challanNo}
                      onChange={(e) => setChallanNo(e.target.value)}
                      placeholder="Challan #"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Vehicle #
                    </label>
                    <input
                      type="text"
                      value={vehicleNo}
                      onChange={(e) => setVehicleNo(e.target.value)}
                      placeholder="Vehicle #"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-spr-border bg-spr-subtle p-3 text-sm font-medium">
                  <Camera className="h-4 w-4 text-spr-accent" />
                  <span>
                    {challanFile
                      ? challanFile.name
                      : "Upload Challan / Weighbridge Slip (Required)"}
                  </span>
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    capture="environment"
                    onChange={(e) =>
                      setChallanFile(e.target.files?.[0] ?? null)
                    }
                    className="hidden"
                  />
                </label>
                <input
                  type="text"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Gate inspection notes (optional)"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  Save Gate Entry (GRN)
                </button>
                </form>
              </div>
            )}

            {modalMode === "consumption" && (
              <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 py-4 pb-[calc(1rem+env(safe-area-inset-bottom))] sm:px-6 sm:py-5">
                <form
                  onSubmit={handleConsumptionSubmit}
                  className="space-y-3"
                >
                <div className="space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Material *
                    </label>
                    <ManageMasterLink
                      tab="materials"
                      isOwner={userRole === "owner"}
                    />
                  </div>
                  <select
                    value={matId}
                    onChange={(e) => setMatId(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  >
                    {materials.map((m) => {
                      const stockRow = board.stock_items.find(
                        (s) => s.material_id === m.id
                      );
                      const avail = stockRow ? stockRow.live_stock_qty : 0;
                      return (
                        <option key={m.id} value={String(m.id)}>
                          {m.name} (Avail: {avail} {m.unit})
                        </option>
                      );
                    })}
                  </select>
                </div>
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-3">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Date *
                    </label>
                    <input
                      type="date"
                      required
                      value={consDate}
                      onChange={(e) => setConsDate(e.target.value)}
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Qty Used *
                    </label>
                    <input
                      type="number"
                      min={1}
                      step="1"
                      required
                      value={consQty}
                      onChange={(e) => setConsQty(e.target.value)}
                      placeholder="Qty Used"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Floor / Scope
                    </label>
                    <select
                      value={floorId}
                      onChange={(e) => setFloorId(e.target.value)}
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    >
                      <option value="">Project-Wide</option>
                      {floors.map((f) => (
                        <option key={f.id} value={String(f.id)}>
                          {f.name}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
                <input
                  type="text"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Usage purpose (e.g. 2nd floor column concrete)"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-inverse px-4 py-2.5 text-sm font-medium text-spr-text-inverse"
                >
                  {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                  Log Daily Consumption
                </button>
                </form>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Owner-Only Approve GRN & Raise Supplier Bill Modal */}
      {approveBillGrn && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="approve-raise-bill-title"
          className="fixed inset-0 z-50 flex items-end justify-center bg-spr-inverse/60 p-0 sm:items-center sm:p-4"
        >
          <div className="flex max-h-[92dvh] w-full flex-col overflow-hidden rounded-t-2xl border border-spr-border bg-spr-surface sm:max-w-lg sm:rounded-2xl">
            <div className="flex shrink-0 items-center justify-between border-b border-spr-border px-4 py-3.5 sm:px-6">
              <div>
                <h2
                  id="approve-raise-bill-title"
                  className="text-base font-semibold"
                >
                  Approve Gate Entry &amp; Raise Supplier Bill
                </h2>
                <p className="text-xs text-spr-text-muted">
                  Verifies {approveBillGrn.grn_number} and creates a 3-way matched
                  bill in Material Suppliers.
                </p>
              </div>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setApproveBillGrn(null)}
                className="rounded-lg border border-spr-border bg-spr-subtle p-1.5"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4 py-4 pb-[calc(1rem+env(safe-area-inset-bottom))] sm:px-6">
              <div className="mb-3 rounded-xl border border-spr-border bg-spr-subtle p-3 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-spr-text-primary">
                    {abVendorName}
                  </span>
                  {approveBillGrn.po_number && (
                    <span className="rounded bg-spr-surface px-2 py-0.5 font-mono text-[11px] font-semibold text-spr-accent">
                      {approveBillGrn.po_number}
                    </span>
                  )}
                </div>
                <p className="mt-1 text-spr-text-secondary">
                  {approveBillGrn.material_name} ·{" "}
                  <strong className="font-mono text-spr-text-primary">
                    {approveBillGrn.received_quantity}{" "}
                    {approveBillGrn.material_unit}
                  </strong>
                  {abPoRate !== null && abPoRate > 0
                    ? ` @ ₹${abPoRate.toLocaleString("en-IN")}/${approveBillGrn.material_unit}`
                    : ""}
                </p>
              </div>

              {modalError && (
                <div className="mb-3 flex items-center gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-xs text-spr-error">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span>{modalError}</span>
                </div>
              )}

              <form
                onSubmit={handleApproveAndRaiseBillSubmit}
                className="space-y-3"
              >
                <div className="grid grid-cols-1 items-end gap-2 sm:grid-cols-2">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Supplier Invoice / Challan # *
                    </label>
                    <input
                      type="text"
                      required
                      value={abInvoiceNo}
                      onChange={(e) => setAbInvoiceNo(e.target.value)}
                      placeholder="e.g. INV-2026-014"
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Bill Date *
                    </label>
                    <input
                      type="date"
                      required
                      value={abBillDate}
                      onChange={(e) => setAbBillDate(e.target.value)}
                      className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 items-end gap-2">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Base Amount (₹) *
                    </label>
                    <input
                      type="number"
                      required
                      min={1}
                      step="0.01"
                      value={abBaseAmount}
                      onChange={(e) => setAbBaseAmount(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      placeholder="Base ₹"
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      GST (₹)
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="0.01"
                      value={abGstAmount}
                      onChange={(e) => setAbGstAmount(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-3 items-end gap-2">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      TDS Cut (₹)
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="0.01"
                      value={abTdsAmount}
                      onChange={(e) => setAbTdsAmount(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Short / Damage (₹)
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="0.01"
                      value={abDebitAmount}
                      onChange={(e) => setAbDebitAmount(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-spr-text-secondary">
                      Minus Advance (₹)
                    </label>
                    <input
                      type="number"
                      min={0}
                      step="0.01"
                      value={abAdvanceAmount}
                      onChange={(e) => setAbAdvanceAmount(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      className="no-spinner h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                    />
                  </div>
                </div>

                <div className="flex items-center justify-between rounded-xl border border-spr-border bg-spr-subtle px-3.5 py-2.5 text-sm">
                  <span className="font-medium text-spr-text-secondary">
                    Net Payable to Supplier
                  </span>
                  <span className="font-mono text-base font-extrabold tabular-nums text-spr-text-primary">
                    ₹
                    {Math.max(
                      0,
                      Math.round(
                        ((Number(abBaseAmount) || 0) +
                          (Number(abGstAmount) || 0) -
                          (Number(abTdsAmount) || 0) -
                          (Number(abDebitAmount) || 0) -
                          (Number(abAdvanceAmount) || 0)) *
                          100
                      ) / 100
                    ).toLocaleString("en-IN")}
                  </span>
                </div>

                {canApproveSupplierBill ? (
                  <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-spr-border bg-spr-subtle/60 px-3 py-2 text-xs text-spr-text-primary">
                    <input
                      type="checkbox"
                      checked={abApproveNow}
                      onChange={(e) => setAbApproveNow(e.target.checked)}
                      className="h-4 w-4 rounded border-spr-border accent-spr-accent"
                    />
                    <span>
                      Approve Supplier Bill immediately (ready for payout in
                      Material Suppliers)
                    </span>
                  </label>
                ) : (
                  <p className="rounded-xl border border-spr-border bg-spr-subtle/60 px-3 py-2 text-xs text-spr-text-secondary">
                    Supplier Bill will be created as{" "}
                    <strong className="text-spr-text-primary">
                      Pending Approval
                    </strong>{" "}
                    for Owner / Project Owner sign-off.
                  </p>
                )}

                <input
                  type="text"
                  value={abNotes}
                  onChange={(e) => setAbNotes(e.target.value)}
                  placeholder="Optional bill / verification remarks"
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />

                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-success px-4 py-2.5 text-sm font-semibold text-spr-text-inverse shadow-xs transition hover:opacity-90 disabled:opacity-60"
                >
                  {saving ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Receipt className="h-4 w-4" />
                  )}
                  Approve Gate Entry &amp; Raise Bill
                </button>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* Challan Photo Preview Modal */}
      {previewPhotoUrl && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Delivery challan photo preview"
          className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/75 p-4"
        >
          <div className="w-full max-w-lg rounded-2xl border border-spr-border bg-spr-surface p-4">
            <div className="mb-3 flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-sm font-semibold">
                <CheckCircle2 className="h-4 w-4 text-spr-accent" />
                Delivery Challan / Weighbridge Slip
              </span>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setPreviewPhotoUrl(null)}
                className="rounded-lg border border-spr-border bg-spr-subtle p-1"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <Image
              src={previewPhotoUrl}
              alt="Challan slip"
              width={600}
              height={420}
              unoptimized
              className="max-h-[65vh] w-full rounded-xl object-contain bg-spr-subtle"
            />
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

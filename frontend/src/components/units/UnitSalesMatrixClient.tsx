"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
  Building2,
  CheckCircle2,
  Clock,
  Edit3,
  FileSpreadsheet,
  Layers,
  Lock,
  Plus,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
  UserCheck,
  X,
} from "lucide-react";
import { useActiveProject } from "@/context/ActiveProjectContext";
import { KpiCard } from "@/components/ui/KpiCard";
import { ManageMasterLink } from "@/components/ui/ManageMasterLink";
import { TermTooltip } from "@/components/ui/TermTooltip";
import { PaymentPlanTemplatesModal } from "@/components/units/PaymentPlanTemplatesModal";
import { UnitCostSheetModalPanel } from "@/components/units/UnitCostSheetModalPanel";
import { optionLabel, optionsByCategory } from "@/controllers/masterController";
import {
  batchCreateUnits,
  createUnit,
  deleteUnit,
  fetchProjectUnitMatrix,
  holdUnit,
  releaseUnitHold,
  transitionUnitStatus,
  updateUnit,
} from "@/controllers/unitController";
import {
  ConstructionStageItem,
  FloorUnitGroup,
  MasterOption,
  PaymentPlanTemplateItem,
  ProjectSummary,
  ProjectUnitMatrix,
  UnitItem,
  UnitStatus,
  UnitType,
  UserRole,
} from "@/models/models";
import { ApiError } from "@/utils/api";
import {
  sanitizeIndianMobileInput,
  validateOptionalIndianMobile,
  validateRequiredText,
} from "@/utils/validators";

const FALLBACK_UNIT_TYPE_LABELS: Record<string, string> = {
  "1_bhk": "1 BHK",
  "2_bhk": "2 BHK",
  "3_bhk": "3 BHK",
  "4_bhk": "4 BHK",
  "5_bhk": "5 BHK",
  shop: "Commercial Shop",
};

const FALLBACK_FACINGS = [
  "North-East",
  "East",
  "North",
  "West",
  "South",
  "Corner",
  "Park Facing",
  "Road Facing",
];

const FALLBACK_HOLD_DURATIONS = [
  { code: "24", label: "24 Hours" },
  { code: "48", label: "48 Hours (Default)" },
  { code: "72", label: "72 Hours" },
  { code: "168", label: "7 Days" },
];

const STATUS_META: Record<
  UnitStatus,
  {
    label: string;
    cardClass: string;
    badgeClass: string;
    dotClass: string;
  }
> = {
  available: {
    label: "Available",
    cardClass:
      "border-spr-success/40 bg-spr-success/5 hover:border-spr-success",
    badgeClass: "bg-spr-success/15 text-spr-success",
    dotClass: "bg-spr-success",
  },
  on_hold: {
    label: "On Hold / Token",
    cardClass:
      "border-spr-warning/50 bg-spr-warning/10 hover:border-spr-warning",
    badgeClass: "bg-spr-warning/15 text-spr-warning",
    dotClass: "bg-spr-warning",
  },
  booked: {
    label: "Booked",
    cardClass: "border-spr-info/50 bg-spr-info/10 hover:border-spr-info",
    badgeClass: "bg-spr-info/15 text-spr-info",
    dotClass: "bg-spr-info",
  },
  sold: {
    label: "Sold / Handed Over",
    cardClass: "border-spr-border bg-spr-subtle/70 hover:border-spr-text-muted",
    badgeClass: "bg-spr-inverse text-spr-text-inverse",
    dotClass: "bg-spr-inverse",
  },
};

function formatInr(amount: number): string {
  return `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

function formatCountdown(expiresAtIso: string | null, nowMs: number): string {
  if (!expiresAtIso) return "—";
  const diffSec = Math.floor((new Date(expiresAtIso).getTime() - nowMs) / 1000);
  if (diffSec <= 0) return "Expired";
  const hrs = Math.floor(diffSec / 3600);
  const mins = Math.floor((diffSec % 3600) / 60);
  const secs = diffSec % 60;
  if (hrs >= 1) return `${hrs}h ${mins}m left`;
  return `${mins}m ${secs}s left`;
}

export function UnitSalesMatrixClient({
  projects,
  initialMatrix,
  initialTemplates = [],
  masterOptions = [],
  activeStages = [],
  userRole,
}: {
  projects: ProjectSummary[];
  initialMatrix: ProjectUnitMatrix | null;
  initialTemplates?: PaymentPlanTemplateItem[];
  masterOptions?: MasterOption[];
  activeStages?: ConstructionStageItem[];
  userRole: UserRole;
}) {
  const unitTypeOptions = useMemo(() => {
    const dbOpts = optionsByCategory(masterOptions, "unit_type");
    return dbOpts.length > 0
      ? dbOpts.map((o) => ({ code: o.code, label: o.label }))
      : Object.entries(FALLBACK_UNIT_TYPE_LABELS).map(([code, label]) => ({
          code,
          label,
        }));
  }, [masterOptions]);

  const facingOptions = useMemo(() => {
    const dbOpts = optionsByCategory(masterOptions, "unit_facing");
    return dbOpts.length > 0
      ? dbOpts.map((o) => ({ code: o.code, label: o.label }))
      : FALLBACK_FACINGS.map((f) => ({ code: f, label: f }));
  }, [masterOptions]);

  const holdDurationOptions = useMemo(() => {
    const dbOpts = optionsByCategory(masterOptions, "hold_duration");
    return dbOpts.length > 0
      ? dbOpts.map((o) => ({ code: o.code, label: o.label }))
      : FALLBACK_HOLD_DURATIONS;
  }, [masterOptions]);

  const unitTypeLabel = useCallback(
    (code: string) =>
      optionLabel(masterOptions, "unit_type", code, FALLBACK_UNIT_TYPE_LABELS),
    [masterOptions]
  );
  const { activeProjectId } = useActiveProject();
  const lastProjectIdRef = useRef<number>(initialMatrix?.project_id ?? 0);
  const [matrix, setMatrix] = useState<ProjectUnitMatrix | null>(initialMatrix);
  const [templates, setTemplates] =
    useState<PaymentPlanTemplateItem[]>(initialTemplates);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [nowMs, setNowMs] = useState<number>(() => Date.now());

  // Filters
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<"all" | UnitStatus>("all");
  const [typeFilter, setTypeFilter] = useState<"all" | UnitType>("all");
  const [facingFilter, setFacingFilter] = useState<string>("all");

  // Modals
  const [modalMode, setModalMode] = useState<
    | null
    | "create_unit"
    | "batch_units"
    | "edit_unit"
    | "unit_detail"
    | "payment_plans"
  >(null);
  const [selectedUnit, setSelectedUnit] = useState<UnitItem | null>(null);
  const [actionPanel, setActionPanel] = useState<
    "overview" | "hold" | "book" | "cost_sheet"
  >("overview");

  // Create / Edit Unit form state
  const [fFloorId, setFFloorId] = useState<number>(0);
  const [fUnitNumber, setFUnitNumber] = useState("");
  const [fUnitType, setFUnitType] = useState<UnitType>("3_bhk");
  const [fCarpet, setFCarpet] = useState("1240");
  const [fSba, setFSba] = useState("1580");
  const [fFacing, setFFacing] = useState("North-East");
  const [fRate, setFRate] = useState("6150");
  const [fPlc, setFPlc] = useState("0");
  const [fParking, setFParking] = useState("250000");
  const [fNotes, setFNotes] = useState("");

  // Batch generate form state
  const [bPrefix, setBPrefix] = useState("1");
  const [bStart, setBStart] = useState("1");
  const [bCount, setBCount] = useState("4");

  // Hold / Book action state
  const [hProspectName, setHProspectName] = useState("");
  const [hProspectPhone, setHProspectPhone] = useState("");
  const [hHoldHours, setHHoldHours] = useState(
    holdDurationOptions[1]?.code ?? holdDurationOptions[0]?.code ?? "48"
  );
  const [hHoldNotes, setHHoldNotes] = useState("");
  const [bookBuyerName, setBookBuyerName] = useState("");
  const [bookNotes, setBookNotes] = useState("");

  const sellableFloors: FloorUnitGroup[] = useMemo(
    () =>
      (matrix?.floors ?? []).filter(
        (f) => f.floor_type !== "stilt_basement" && f.floor_type !== "terrace"
      ),
    [matrix]
  );

  const reloadMatrix = useCallback(async (projectId: number) => {
    setLoading(true);
    setError(null);
    try {
      const updated = await fetchProjectUnitMatrix(projectId);
      setMatrix(updated);
      setNowMs(Date.now());
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to load unit inventory matrix."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  // Tick hold countdowns every second & refresh when an active hold expires
  useEffect(() => {
    const hasActiveHold = (matrix?.floors ?? []).some((fl) =>
      fl.units.some((u) => u.status === "on_hold" && u.hold_expires_at)
    );
    if (!hasActiveHold || !matrix) return;

    const timer = window.setInterval(() => {
      const current = Date.now();
      setNowMs(current);
      const anyExpired = matrix.floors.some((fl) =>
        fl.units.some(
          (u) =>
            u.status === "on_hold" &&
            u.hold_expires_at &&
            new Date(u.hold_expires_at).getTime() <= current
        )
      );
      if (anyExpired && !loading) {
        void reloadMatrix(matrix.project_id);
      }
    }, 1000);

    return () => window.clearInterval(timer);
  }, [matrix, loading, reloadMatrix]);

  useEffect(() => {
    if (!activeProjectId || activeProjectId === lastProjectIdRef.current) return;
    lastProjectIdRef.current = activeProjectId;
    void reloadMatrix(activeProjectId);
  }, [activeProjectId, reloadMatrix]);

  const distinctFacings = useMemo(() => {
    const set = new Set<string>(facingOptions.map((f) => f.code));
    for (const floor of matrix?.floors ?? []) {
      for (const u of floor.units) {
        if (u.facing) set.add(u.facing);
      }
    }
    return Array.from(set).sort();
  }, [matrix, facingOptions]);

  const filteredFloors = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return (matrix?.floors ?? []).map((floor) => ({
      ...floor,
      units: floor.units.filter((u) => {
        if (statusFilter !== "all" && u.status !== statusFilter) return false;
        if (typeFilter !== "all" && u.unit_type !== typeFilter) return false;
        if (facingFilter !== "all" && (u.facing ?? "") !== facingFilter) {
          return false;
        }
        if (q) {
          const hay = [
            u.unit_number,
            u.hold_prospect_name ?? "",
            u.buyer_name_ref ?? "",
            u.facing ?? "",
            unitTypeLabel(u.unit_type),
          ]
            .join(" ")
            .toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      }),
    }));
  }, [matrix, statusFilter, typeFilter, facingFilter, searchQuery, unitTypeLabel]);

  const openCreateModal = (mode: "create_unit" | "batch_units") => {
    const defaultFloor = sellableFloors[0];
    setFFloorId(defaultFloor?.floor_id ?? 0);
    setFUnitNumber("");
    if (defaultFloor?.floor_type === "ground_shops") {
      setFUnitType("shop");
      setFCarpet("350");
      setFSba("450");
      setFRate("11500");
      setFParking("0");
      setBPrefix("G-");
    } else {
      setFUnitType("3_bhk");
      setFCarpet("1240");
      setFSba("1580");
      setFRate("6150");
      setFParking("250000");
      setBPrefix(String(defaultFloor?.floor_number || 1));
    }
    setFFacing(facingOptions[0]?.code ?? "North-East");
    setFPlc("0");
    setFNotes("");
    setBStart("1");
    setBCount("4");
    setError(null);
    setModalMode(mode);
  };

  const openUnitDetail = (unit: UnitItem) => {
    setSelectedUnit(unit);
    setActionPanel("overview");
    setHProspectName("");
    setHProspectPhone("");
    setHHoldHours(
      holdDurationOptions.find((o) => o.code === "48")?.code ??
        holdDurationOptions[0]?.code ??
        "48"
    );
    setHHoldNotes("");
    setBookBuyerName(unit.hold_prospect_name ?? "");
    setBookNotes("");
    setError(null);
    setModalMode("unit_detail");
  };

  const openEditUnit = (unit: UnitItem) => {
    setSelectedUnit(unit);
    setFFloorId(unit.floor_id);
    setFUnitNumber(unit.unit_number);
    setFUnitType(unit.unit_type);
    setFCarpet(String(unit.carpet_area_sqft));
    setFSba(String(unit.super_built_up_area_sqft));
    setFFacing(unit.facing ?? "");
    setFRate(String(unit.rate_per_sqft));
    setFPlc(String(unit.plc_amount));
    setFParking(String(unit.parking_charges));
    setFNotes(unit.notes ?? "");
    setError(null);
    setModalMode("edit_unit");
  };

  const handleSaveUnit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!matrix) return;
    setSaving(true);
    setError(null);
    try {
      if (modalMode === "create_unit") {
        await createUnit(matrix.project_id, {
          floor_id: fFloorId,
          unit_number: fUnitNumber.trim(),
          unit_type: fUnitType,
          carpet_area_sqft: Number(fCarpet),
          super_built_up_area_sqft: Number(fSba),
          facing: fFacing.trim() || null,
          rate_per_sqft: Number(fRate),
          plc_amount: Number(fPlc),
          parking_charges: Number(fParking),
          notes: fNotes.trim() || null,
        });
      } else if (modalMode === "batch_units") {
        await batchCreateUnits(matrix.project_id, {
          floor_id: fFloorId,
          prefix: bPrefix.trim(),
          start_number: Number(bStart),
          count: Number(bCount),
          pad_width: 2,
          unit_type: fUnitType,
          carpet_area_sqft: Number(fCarpet),
          super_built_up_area_sqft: Number(fSba),
          facing: fFacing.trim() || null,
          rate_per_sqft: Number(fRate),
          plc_amount: Number(fPlc),
          parking_charges: Number(fParking),
          notes: fNotes.trim() || null,
        });
      } else if (modalMode === "edit_unit" && selectedUnit) {
        await updateUnit(selectedUnit.id, {
          unit_number: fUnitNumber.trim(),
          unit_type: fUnitType,
          carpet_area_sqft: Number(fCarpet),
          super_built_up_area_sqft: Number(fSba),
          facing: fFacing.trim() || null,
          rate_per_sqft: Number(fRate),
          plc_amount: Number(fPlc),
          parking_charges: Number(fParking),
          notes: fNotes.trim() || null,
        });
      }
      setModalMode(null);
      await reloadMatrix(matrix.project_id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save unit.");
    } finally {
      setSaving(false);
    }
  };

  const handlePlaceHold = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedUnit || !matrix) return;
    const nameCheck = validateRequiredText(
      hProspectName,
      "Prospect / Buyer Name",
      2
    );
    if (nameCheck.error) {
      setError(nameCheck.error);
      return;
    }
    const phoneCheck = validateOptionalIndianMobile(
      hProspectPhone,
      "Mobile Number"
    );
    if (phoneCheck.error) {
      setError(phoneCheck.error);
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const updated = await holdUnit(selectedUnit.id, {
        prospect_name: nameCheck.value,
        prospect_phone: phoneCheck.value,
        hold_hours: Number(hHoldHours),
        hold_notes: hHoldNotes.trim() || null,
      });
      setSelectedUnit(updated);
      setActionPanel("overview");
      await reloadMatrix(matrix.project_id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to hold unit.");
    } finally {
      setSaving(false);
    }
  };

  const handleReleaseHold = async () => {
    if (!selectedUnit || !matrix) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await releaseUnitHold(selectedUnit.id);
      setSelectedUnit(updated);
      setActionPanel("overview");
      await reloadMatrix(matrix.project_id);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to release hold."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleTransition = async (
    targetStatus: UnitStatus,
    buyerName?: string,
    notes?: string
  ) => {
    if (!selectedUnit || !matrix) return;
    if (targetStatus === "booked" && buyerName !== undefined) {
      const buyerCheck = validateRequiredText(buyerName, "Buyer Full Name", 2);
      if (buyerCheck.error) {
        setError(buyerCheck.error);
        return;
      }
    }
    setSaving(true);
    setError(null);
    try {
      const updated = await transitionUnitStatus(selectedUnit.id, {
        target_status: targetStatus,
        buyer_name_ref: buyerName?.trim() || undefined,
        notes: notes?.trim() || undefined,
      });
      setSelectedUnit(updated);
      setActionPanel("overview");
      await reloadMatrix(matrix.project_id);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to update unit status."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteUnit = async () => {
    if (!selectedUnit || !matrix) return;
    setSaving(true);
    setError(null);
    try {
      await deleteUnit(selectedUnit.id);
      setModalMode(null);
      setSelectedUnit(null);
      await reloadMatrix(matrix.project_id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete unit.");
    } finally {
      setSaving(false);
    }
  };

  if (!projects.length) {
    return (
      <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center">
        <Building2 className="mx-auto h-8 w-8 text-spr-text-muted" />
        <h1 className="mt-3 text-lg font-semibold">No Projects Found</h1>
        <p className="mt-1 text-sm text-spr-text-secondary">
          Create a project and configure its floor hierarchy before adding units.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 rounded-2xl border border-spr-border bg-spr-surface p-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-spr-accent">
            <Building2 className="h-4 w-4" />
            <span>Live Sales Inventory</span>
          </div>
          <h1 className="mt-1 text-xl font-bold text-spr-text-primary">
            Flats &amp; Shops Board
          </h1>
          <p className="text-sm text-spr-text-secondary">
            Live floor-wise flat &amp; shop availability with token hold timers
            and double-booking lock.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => matrix && reloadMatrix(matrix.project_id)}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm font-medium text-spr-text-primary hover:bg-spr-elevated disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            <span>Refresh</span>
          </button>
          <button
            type="button"
            onClick={() => {
              setError(null);
              setModalMode("payment_plans");
            }}
            className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3.5 py-2 text-sm font-medium text-spr-text-primary hover:bg-spr-subtle"
          >
            <FileSpreadsheet className="h-4 w-4 text-spr-accent" />
            <span>Payment Plans</span>
          </button>
          <button
            type="button"
            onClick={() => openCreateModal("batch_units")}
            disabled={!sellableFloors.length}
            className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3.5 py-2 text-sm font-medium text-spr-text-primary hover:bg-spr-subtle disabled:opacity-50"
          >
            <Layers className="h-4 w-4 text-spr-accent" />
            <span>Add Multiple Flats</span>
          </button>
          <button
            type="button"
            onClick={() => openCreateModal("create_unit")}
            disabled={!sellableFloors.length}
            className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-4 py-2 text-sm font-semibold text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-50"
          >
            <Plus className="h-4 w-4" />
            <span>Add Flat / Shop</span>
          </button>
        </div>
      </div>

      {/* Auto-released hold notice */}
      {matrix && matrix.auto_released_holds_count > 0 && (
        <div className="flex items-center gap-2.5 rounded-xl border border-spr-info/40 bg-spr-info/10 px-4 py-3 text-sm text-spr-info">
          <Clock className="h-4 w-4 shrink-0" />
          <span>
            {matrix.auto_released_holds_count} expired token hold
            {matrix.auto_released_holds_count > 1 ? "s were" : " was"}{" "}
            automatically released back to <strong>Available</strong>.
          </span>
        </div>
      )}

      {error && !modalMode && (
        <div className="flex items-center gap-2 rounded-xl border border-spr-error/40 bg-spr-error/10 px-4 py-3 text-sm text-spr-error">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Summary KPI cards */}
      {matrix && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          <KpiCard
            variant="neutral"
            size="sm"
            label="Total Units"
            value={matrix.summary.total_units}
            subtitle={matrix.project_code}
          />
          <KpiCard
            variant="tint-success"
            size="sm"
            label="Available"
            value={matrix.summary.available_count}
            subtitle="Ready to sell"
          />
          <KpiCard
            variant="tint-warning"
            size="sm"
            label="On Hold"
            value={matrix.summary.on_hold_count}
            subtitle="Token timer active"
          />
          <KpiCard
            variant="tint-indigo"
            size="sm"
            label="Booked"
            value={matrix.summary.booked_count}
            subtitle="Confirmed"
          />
          <KpiCard
            variant="solid-indigo"
            size="sm"
            label="Sold"
            value={matrix.summary.sold_count}
            subtitle="Handed over"
          />
          <KpiCard
            variant="solid-emerald"
            size="sm"
            label="Booked / Sold Value"
            value={formatInr(matrix.summary.total_booked_sold_value)}
            subtitle={`Open: ${formatInr(matrix.summary.total_available_value)}`}
          />
        </div>
      )}

      {/* Filter Bar */}
      <div className="flex flex-col gap-3 rounded-2xl border border-spr-border bg-spr-surface p-4 lg:flex-row lg:items-center lg:justify-between">
        <div
          role="group"
          aria-label="Filter units by status"
          className="inline-flex max-w-full flex-wrap items-center gap-1 rounded-xl border border-spr-border/70 bg-spr-subtle p-1 sm:shrink-0 sm:flex-nowrap"
        >
          {(
            [
              ["all", "All Statuses"],
              ["available", "Available"],
              ["on_hold", "On Hold"],
              ["booked", "Booked"],
              ["sold", "Sold"],
            ] as const
          ).map(([val, label]) => (
            <button
              key={val}
              type="button"
              aria-pressed={statusFilter === val}
              onClick={() => setStatusFilter(val)}
              className={`shrink-0 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs transition ${
                statusFilter === val
                  ? "bg-spr-surface font-semibold text-spr-text-primary shadow-xs"
                  : "font-medium text-spr-text-secondary hover:text-spr-text-primary"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-spr-text-muted" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search unit # or buyer..."
              className="w-48 rounded-xl border border-spr-border bg-spr-page py-1.5 pl-9 pr-3 text-sm text-spr-text-primary focus:border-spr-accent focus:outline-none"
            />
          </div>
          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value as "all" | UnitType)}
            className="rounded-xl border border-spr-border bg-spr-page px-3 py-1.5 text-sm text-spr-text-primary focus:border-spr-accent focus:outline-none"
          >
            <option value="all">All Types</option>
            {unitTypeOptions.map((opt) => (
              <option key={opt.code} value={opt.code}>
                {opt.label}
              </option>
            ))}
          </select>
          <select
            value={facingFilter}
            onChange={(e) => setFacingFilter(e.target.value)}
            className="rounded-xl border border-spr-border bg-spr-page px-3 py-1.5 text-sm text-spr-text-primary focus:border-spr-accent focus:outline-none"
          >
            <option value="all">All Facings</option>
            {distinctFacings.map((f) => (
              <option key={f} value={f}>
                {f}
              </option>
            ))}
          </select>
          <span className="inline-flex shrink-0 items-center gap-2.5">
            <ManageMasterLink
              tab="unit_type"
              isOwner={userRole === "owner"}
              label="Edit types"
            />
            <ManageMasterLink
              tab="unit_facing"
              isOwner={userRole === "owner"}
              label="Edit facings"
            />
          </span>
        </div>
      </div>

      {/* Floor-by-Floor Elevation Matrix */}
      <div className="space-y-4">
        {filteredFloors.length === 0 ? (
          <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center text-sm text-spr-text-secondary">
            No sellable floors configured for this project yet.
          </div>
        ) : (
          filteredFloors.map((floor) => (
            <section
              key={floor.floor_id}
              className="rounded-2xl border border-spr-border bg-spr-surface p-4 sm:p-5"
            >
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-spr-border pb-2.5">
                <div className="flex items-center gap-2">
                  <span className="rounded-lg bg-spr-subtle px-2.5 py-1 text-xs font-bold text-spr-text-primary">
                    {floor.floor_name}
                  </span>
                  <span className="text-xs text-spr-text-muted">
                    {floor.units.length} unit{floor.units.length === 1 ? "" : "s"}
                  </span>
                </div>
                <div className="flex items-center gap-3 text-xs text-spr-text-secondary">
                  <span>
                    Avail:{" "}
                    <strong>
                      {floor.units.filter((u) => u.status === "available").length}
                    </strong>
                  </span>
                  <span>
                    Hold:{" "}
                    <strong>
                      {floor.units.filter((u) => u.status === "on_hold").length}
                    </strong>
                  </span>
                  <span>
                    Booked/Sold:{" "}
                    <strong>
                      {
                        floor.units.filter(
                          (u) => u.status === "booked" || u.status === "sold"
                        ).length
                      }
                    </strong>
                  </span>
                </div>
              </div>

              {floor.units.length === 0 ? (
                <p className="py-4 text-center text-xs text-spr-text-muted">
                  No units match the active filters on this floor.
                </p>
              ) : (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  {floor.units.map((unit) => {
                    const meta = STATUS_META[unit.status];
                    return (
                      <button
                        key={unit.id}
                        type="button"
                        onClick={() => openUnitDetail(unit)}
                        className={`flex flex-col justify-between rounded-xl border p-3.5 text-left transition ${meta.cardClass}`}
                      >
                        <div>
                          <div className="flex flex-wrap items-center justify-between gap-1.5">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="text-base font-bold text-spr-text-primary">
                                {unit.unit_number}
                              </span>
                              <span className="shrink-0 whitespace-nowrap rounded-md bg-spr-surface px-1.5 py-0.5 text-[11px] font-semibold text-spr-text-secondary">
                                {unitTypeLabel(unit.unit_type)}
                              </span>
                            </div>
                            <span
                              className={`shrink-0 whitespace-nowrap rounded-full px-2 py-0.5 text-[11px] font-semibold ${meta.badgeClass}`}
                            >
                              {meta.label}
                            </span>
                          </div>

                          <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-spr-text-secondary">
                            <span>{unit.super_built_up_area_sqft} sq.ft SBA</span>
                            {unit.facing && <span>· {unit.facing}</span>}
                          </div>
                        </div>

                        <div className="mt-3 border-t border-spr-border/60 pt-2">
                          <div className="flex items-center justify-between">
                            <span className="text-sm font-bold text-spr-text-primary">
                              {formatInr(unit.indicative_total)}
                            </span>
                            <span className="text-[11px] text-spr-text-muted">
                              {formatInr(unit.rate_per_sqft)}/sq.ft
                            </span>
                          </div>

                          {unit.status === "on_hold" && (
                            <div className="mt-1.5 flex items-center justify-between text-[11px] font-medium text-spr-warning">
                              <span className="truncate">
                                {unit.hold_prospect_name}
                              </span>
                              <span className="inline-flex shrink-0 items-center gap-1">
                                <Clock className="h-3 w-3" />
                                {formatCountdown(unit.hold_expires_at, nowMs)}
                              </span>
                            </div>
                          )}

                          {(unit.status === "booked" || unit.status === "sold") &&
                            unit.buyer_name_ref && (
                              <div className="mt-1.5 truncate text-[11px] font-medium text-spr-text-secondary">
                                Buyer: {unit.buyer_name_ref}
                              </div>
                            )}
                        </div>
                      </button>
                    );
                  })}
                </div>
              )}
            </section>
          ))
        )}
      </div>

      {/* Add / Batch / Edit Unit Modal */}
      {(modalMode === "create_unit" ||
        modalMode === "batch_units" ||
        modalMode === "edit_unit") && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="unit-form-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/60 p-4"
        >
          <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-spr-border bg-spr-surface p-6 shadow-xl">
            <div className="flex items-center justify-between border-b border-spr-border pb-3">
              <h2
                id="unit-form-modal-title"
                className="text-lg font-bold text-spr-text-primary"
              >
                {modalMode === "create_unit"
                  ? "Add Unit to Floor"
                  : modalMode === "batch_units"
                    ? "Batch Generate Floor Units"
                    : `Edit Unit ${selectedUnit?.unit_number}`}
              </h2>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setModalMode(null)}
                className="rounded-lg p-1 text-spr-text-muted hover:bg-spr-subtle"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {error && (
              <div className="mt-3 rounded-xl border border-spr-error/40 bg-spr-error/10 p-3 text-sm text-spr-error">
                {error}
              </div>
            )}

            <form onSubmit={handleSaveUnit} className="mt-4 space-y-3.5">
              {modalMode !== "edit_unit" && (
                <div>
                  <label className="block text-xs font-semibold text-spr-text-secondary">
                    Building Floor
                  </label>
                  <select
                    value={fFloorId}
                    onChange={(e) => setFFloorId(Number(e.target.value))}
                    required
                    className="mt-1 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  >
                    {sellableFloors.map((fl) => (
                      <option key={fl.floor_id} value={fl.floor_id}>
                        {fl.floor_name}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              {modalMode === "batch_units" ? (
                <div className="grid grid-cols-1 items-end gap-3 sm:grid-cols-3">
                  <div>
                    <label className="block text-xs font-semibold text-spr-text-secondary">
                      Prefix
                    </label>
                    <input
                      type="text"
                      value={bPrefix}
                      onChange={(e) => setBPrefix(e.target.value)}
                      required
                      placeholder="e.g. 3 or G-"
                      className="mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-spr-text-secondary">
                      Start #
                    </label>
                    <input
                      type="number"
                      min={1}
                      value={bStart}
                      onChange={(e) => setBStart(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      required
                      className="no-spinner mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-spr-text-secondary">
                      Count
                    </label>
                    <input
                      type="number"
                      min={1}
                      max={30}
                      value={bCount}
                      onChange={(e) => setBCount(e.target.value)}
                      onWheel={(e) => e.currentTarget.blur()}
                      required
                      className="no-spinner mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                    />
                  </div>
                </div>
              ) : (
                <div>
                  <label className="block text-xs font-semibold text-spr-text-secondary">
                    Unit Number
                  </label>
                  <input
                    type="text"
                    value={fUnitNumber}
                    onChange={(e) => setFUnitNumber(e.target.value)}
                    required
                    placeholder="e.g. 201 or G-01"
                    className="mt-1 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  />
                </div>
              )}

              <div className="grid grid-cols-1 items-end gap-3 sm:grid-cols-2">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <label className="block text-xs font-semibold text-spr-text-secondary">
                      Flat / Shop Type
                    </label>
                    <ManageMasterLink
                      tab="unit_type"
                      isOwner={userRole === "owner"}
                    />
                  </div>
                  <select
                    value={fUnitType}
                    onChange={(e) => setFUnitType(e.target.value as UnitType)}
                    className="mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  >
                    {unitTypeOptions.map((opt) => (
                      <option key={opt.code} value={opt.code}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <label className="block text-xs font-semibold text-spr-text-secondary">
                      Facing
                    </label>
                    <ManageMasterLink
                      tab="unit_facing"
                      isOwner={userRole === "owner"}
                    />
                  </div>
                  <select
                    value={fFacing}
                    onChange={(e) => setFFacing(e.target.value)}
                    className="mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  >
                    <option value="">Standard / Unspecified</option>
                    {facingOptions.map((opt) => (
                      <option key={opt.code} value={opt.code}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 items-end gap-3 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-semibold text-spr-text-secondary">
                    <TermTooltip
                      term="carpet_area"
                      label="Carpet Area (sq.ft)"
                      align="left"
                    />
                  </label>
                  <input
                    type="number"
                    min="1"
                    step="0.01"
                    value={fCarpet}
                    onChange={(e) => setFCarpet(e.target.value)}
                    onWheel={(e) => e.currentTarget.blur()}
                    required
                    className="no-spinner mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-spr-text-secondary">
                    <TermTooltip
                      term="sba"
                      label="Super Built-Up (sq.ft)"
                      align="right"
                    />
                  </label>
                  <input
                    type="number"
                    min="1"
                    step="0.01"
                    value={fSba}
                    onChange={(e) => setFSba(e.target.value)}
                    onWheel={(e) => e.currentTarget.blur()}
                    required
                    className="no-spinner mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 items-end gap-3 sm:grid-cols-3">
                <div>
                  <label className="block text-xs font-semibold text-spr-text-secondary">
                    Rate / sq.ft (₹)
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={fRate}
                    onChange={(e) => setFRate(e.target.value)}
                    onWheel={(e) => e.currentTarget.blur()}
                    required
                    className="no-spinner mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-spr-text-secondary">
                    <TermTooltip term="plc" label="Location Charge (PLC ₹)" align="center" />
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={fPlc}
                    onChange={(e) => setFPlc(e.target.value)}
                    onWheel={(e) => e.currentTarget.blur()}
                    className="no-spinner mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-spr-text-secondary">
                    Parking (₹)
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={fParking}
                    onChange={(e) => setFParking(e.target.value)}
                    onWheel={(e) => e.currentTarget.blur()}
                    className="no-spinner mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-spr-text-secondary">
                  Notes
                </label>
                <textarea
                  rows={2}
                  value={fNotes}
                  onChange={(e) => setFNotes(e.target.value)}
                  placeholder="Optional corner unit or specification notes"
                  className="mt-1 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setModalMode(null)}
                  className="rounded-xl border border-spr-border px-4 py-2 text-sm font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-xl bg-spr-accent px-5 py-2 text-sm font-semibold text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
                >
                  {saving ? "Saving..." : "Save"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Unit Detail & Lifecycle Transition Modal */}
      {modalMode === "unit_detail" && selectedUnit && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="unit-detail-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/60 p-4"
        >
          <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-spr-border bg-spr-surface p-6 shadow-xl">
            <div className="flex items-start justify-between border-b border-spr-border pb-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h2
                    id="unit-detail-modal-title"
                    className="text-xl font-bold text-spr-text-primary"
                  >
                    Unit {selectedUnit.unit_number}
                  </h2>
                  <span
                    className={`whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS_META[selectedUnit.status].badgeClass}`}
                  >
                    {STATUS_META[selectedUnit.status].label}
                  </span>
                </div>
                <p className="mt-0.5 text-xs text-spr-text-secondary">
                  {selectedUnit.floor_name} ·{" "}
                  {unitTypeLabel(selectedUnit.unit_type)}
                  {selectedUnit.facing ? ` · ${selectedUnit.facing}` : ""}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setModalMode(null)}
                className="rounded-lg p-1 text-spr-text-muted hover:bg-spr-subtle"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {error && (
              <div className="mt-3 rounded-xl border border-spr-error/40 bg-spr-error/10 p-3 text-sm text-spr-error">
                {error}
              </div>
            )}

            <div className="mt-3 flex gap-2 border-b border-spr-border pb-2.5">
              <button
                type="button"
                onClick={() => setActionPanel("overview")}
                className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                  actionPanel !== "cost_sheet"
                    ? "bg-spr-accent text-spr-text-inverse"
                    : "border border-spr-border bg-spr-subtle text-spr-text-secondary"
                }`}
              >
                Summary &amp; Status
              </button>
              <button
                type="button"
                onClick={() => setActionPanel("cost_sheet")}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                  actionPanel === "cost_sheet"
                    ? "bg-spr-accent text-spr-text-inverse"
                    : "border border-spr-border bg-spr-subtle text-spr-text-secondary"
                }`}
              >
                <FileSpreadsheet className="h-3.5 w-3.5" />
                <span>Price Sheet &amp; Payment Plan</span>
              </button>
            </div>

            {actionPanel === "cost_sheet" ? (
              <UnitCostSheetModalPanel
                unit={selectedUnit}
                templates={templates}
                masterOptions={masterOptions}
                isOwner={userRole === "owner"}
              />
            ) : (
              <>

            {/* Dimensions & Indicative Pricing */}
            <div className="mt-4 grid grid-cols-2 gap-3 rounded-xl border border-spr-border bg-spr-page p-4 text-sm">
              <div>
                <p className="text-xs text-spr-text-muted">
                  <TermTooltip
                    term="carpet_area"
                    label="Carpet"
                    align="left"
                  />{" "}
                  / <TermTooltip term="sba" label="Total Area" align="left" />
                </p>
                <p className="font-semibold text-spr-text-primary">
                  {selectedUnit.carpet_area_sqft} /{" "}
                  {selectedUnit.super_built_up_area_sqft} sq.ft
                </p>
              </div>
              <div>
                <p className="text-xs text-spr-text-muted">Base Rate</p>
                <p className="font-semibold text-spr-text-primary">
                  {formatInr(selectedUnit.rate_per_sqft)} / sq.ft
                </p>
              </div>
              <div>
                <p className="text-xs text-spr-text-muted">Base Price</p>
                <p className="font-semibold text-spr-text-primary">
                  {formatInr(selectedUnit.base_price)}
                </p>
              </div>
              <div>
                <p className="text-xs text-spr-text-muted">
                  <TermTooltip term="plc" label="Location Charge" align="right" /> + Parking
                </p>
                <p className="font-semibold text-spr-text-primary">
                  {formatInr(selectedUnit.plc_amount)} +{" "}
                  {formatInr(selectedUnit.parking_charges)}
                </p>
              </div>
              <div className="col-span-2 border-t border-spr-border pt-2 flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-spr-text-secondary">
                  Total Price (Before GST)
                </span>
                <span className="text-lg font-bold text-spr-accent">
                  {formatInr(selectedUnit.indicative_total)}
                </span>
              </div>
            </div>

            {/* Active Hold Banner */}
            {selectedUnit.status === "on_hold" && (
              <div className="mt-4 rounded-xl border border-spr-warning/40 bg-spr-warning/10 p-4 text-sm">
                <div className="flex items-center justify-between font-semibold text-spr-warning">
                  <span className="inline-flex items-center gap-1.5">
                    <Clock className="h-4 w-4" />
                    Token Hold Active
                  </span>
                  <span>
                    {formatCountdown(selectedUnit.hold_expires_at, nowMs)}
                  </span>
                </div>
                <p className="mt-1 text-spr-text-primary">
                  Prospect: <strong>{selectedUnit.hold_prospect_name}</strong>
                  {selectedUnit.hold_prospect_phone
                    ? ` (${selectedUnit.hold_prospect_phone})`
                    : ""}
                </p>
                {selectedUnit.hold_notes && (
                  <p className="mt-1 text-xs text-spr-text-secondary">
                    {selectedUnit.hold_notes}
                  </p>
                )}
              </div>
            )}

            {/* Booked / Sold Buyer Info */}
            {(selectedUnit.status === "booked" ||
              selectedUnit.status === "sold") && (
              <div className="mt-4 rounded-xl border border-spr-info/40 bg-spr-info/10 p-4 text-sm">
                <div className="flex items-center gap-2 font-semibold text-spr-info">
                  <UserCheck className="h-4 w-4" />
                  <span>
                    {selectedUnit.status === "sold"
                      ? "Sold & Handed Over"
                      : "Confirmed Booking"}
                  </span>
                </div>
                <p className="mt-1 text-spr-text-primary">
                  Buyer:{" "}
                  <strong>{selectedUnit.buyer_name_ref || "Recorded"}</strong>
                </p>
              </div>
            )}

            {/* Sub-panels for Hold / Direct Book */}
            {actionPanel === "hold" && selectedUnit.status === "available" && (
              <form onSubmit={handlePlaceHold} className="mt-4 space-y-3">
                <h3 className="text-sm font-bold text-spr-text-primary">
                  <TermTooltip
                    term="token_hold"
                    label="Place Soft Token Hold"
                    align="left"
                  />
                </h3>
                <div className="grid grid-cols-2 gap-3">
                  <input
                    type="text"
                    required
                    value={hProspectName}
                    onChange={(e) => setHProspectName(e.target.value)}
                    placeholder="Prospect / Buyer Name *"
                    className="rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  />
                  <input
                    type="tel"
                    inputMode="numeric"
                    maxLength={14}
                    value={hProspectPhone}
                    onChange={(e) =>
                      setHProspectPhone(sanitizeIndianMobileInput(e.target.value))
                    }
                    placeholder="10-digit Mobile Number"
                    className="rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <label className="block text-xs font-semibold text-spr-text-secondary">
                      Hold Expiry Duration (Hours)
                    </label>
                    <ManageMasterLink
                      tab="hold_duration"
                      isOwner={userRole === "owner"}
                    />
                  </div>
                  <select
                    value={hHoldHours}
                    onChange={(e) => setHHoldHours(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  >
                    {holdDurationOptions.map((opt) => (
                      <option key={opt.code} value={opt.code}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
                <textarea
                  rows={2}
                  value={hHoldNotes}
                  onChange={(e) => setHHoldNotes(e.target.value)}
                  placeholder="Token cheque / inquiry notes"
                  className="w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                />
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => setActionPanel("overview")}
                    className="rounded-xl border border-spr-border px-3 py-1.5 text-sm"
                  >
                    Back
                  </button>
                  <button
                    type="submit"
                    disabled={saving}
                    className="rounded-xl bg-spr-warning px-4 py-1.5 text-sm font-semibold text-spr-text-inverse"
                  >
                    {saving ? "Placing Hold..." : "Confirm Hold"}
                  </button>
                </div>
              </form>
            )}

            {actionPanel === "book" &&
              (selectedUnit.status === "available" ||
                selectedUnit.status === "on_hold") && (
                <div className="mt-4 space-y-3">
                  <h3 className="text-sm font-bold text-spr-text-primary">
                    Confirm Unit Booking
                  </h3>
                  <input
                    type="text"
                    required
                    value={bookBuyerName}
                    onChange={(e) => setBookBuyerName(e.target.value)}
                    placeholder="Buyer Full Name *"
                    className="w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  />
                  <textarea
                    rows={2}
                    value={bookNotes}
                    onChange={(e) => setBookNotes(e.target.value)}
                    placeholder="Booking reference / allotment note"
                    className="w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  />
                  <div className="flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() => setActionPanel("overview")}
                      className="rounded-xl border border-spr-border px-3 py-1.5 text-sm"
                    >
                      Back
                    </button>
                    <button
                      type="button"
                      disabled={saving || !bookBuyerName.trim()}
                      onClick={() =>
                        handleTransition("booked", bookBuyerName, bookNotes)
                      }
                      className="rounded-xl bg-spr-info px-4 py-1.5 text-sm font-semibold text-spr-text-inverse disabled:opacity-50"
                    >
                      {saving ? "Booking..." : "Mark as Booked"}
                    </button>
                  </div>
                </div>
              )}

            {/* Overview Actions */}
            {actionPanel === "overview" && (
              <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-spr-border pt-4">
                <div className="flex flex-wrap gap-2">
                  {(selectedUnit.status === "available" ||
                    selectedUnit.status === "on_hold") && (
                    <button
                      type="button"
                      onClick={() => openEditUnit(selectedUnit)}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border px-3 py-1.5 text-xs font-semibold text-spr-text-primary hover:bg-spr-subtle"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                      <span>Edit Unit</span>
                    </button>
                  )}
                  {selectedUnit.status === "available" && (
                    <button
                      type="button"
                      disabled={saving}
                      onClick={handleDeleteUnit}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-spr-error/40 px-3 py-1.5 text-xs font-semibold text-spr-error hover:bg-spr-error/10"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      <span>Delete</span>
                    </button>
                  )}
                </div>

                <div className="flex flex-wrap gap-2">
                  {selectedUnit.status === "available" && (
                    <>
                      <button
                        type="button"
                        onClick={() => setActionPanel("hold")}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-spr-warning px-3.5 py-2 text-xs font-semibold text-spr-text-inverse"
                      >
                        <Clock className="h-3.5 w-3.5" />
                        <span>Place Token Hold</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => setActionPanel("book")}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-3.5 py-2 text-xs font-semibold text-spr-text-inverse hover:bg-spr-accent-hover"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        <span>Mark Booked</span>
                      </button>
                    </>
                  )}

                  {selectedUnit.status === "on_hold" && (
                    <>
                      <button
                        type="button"
                        disabled={saving}
                        onClick={handleReleaseHold}
                        className="rounded-xl border border-spr-border px-3.5 py-2 text-xs font-semibold text-spr-text-primary hover:bg-spr-subtle"
                      >
                        Release Hold
                      </button>
                      <button
                        type="button"
                        onClick={() => setActionPanel("book")}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-spr-info px-3.5 py-2 text-xs font-semibold text-spr-text-inverse"
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        <span>Convert to Booked</span>
                      </button>
                    </>
                  )}

                  {selectedUnit.status === "booked" && (
                    <>
                      {(userRole === "owner" ||
                        userRole === "project_owner") && (
                        <button
                          type="button"
                          disabled={saving}
                          onClick={() => handleTransition("available")}
                          className="rounded-xl border border-spr-error/40 px-3.5 py-2 text-xs font-semibold text-spr-error hover:bg-spr-error/10"
                        >
                          Cancel Booking
                        </button>
                      )}
                      <button
                        type="button"
                        disabled={saving}
                        onClick={() => handleTransition("sold")}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-spr-inverse px-3.5 py-2 text-xs font-semibold text-spr-text-inverse"
                      >
                        <Sparkles className="h-3.5 w-3.5" />
                        <span>Mark Sold / Handed Over</span>
                      </button>
                    </>
                  )}

                  {selectedUnit.status === "sold" && (
                    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-spr-text-muted">
                      <Lock className="h-3.5 w-3.5" />
                      Unit Sold & Locked
                    </span>
                  )}
                </div>
              </div>
            )}
              </>
            )}
          </div>
        </div>
      )}

      {modalMode === "payment_plans" && (
        <PaymentPlanTemplatesModal
          templates={templates}
          activeStages={activeStages}
          isOwner={userRole === "owner"}
          onTemplatesChange={setTemplates}
          onClose={() => setModalMode(null)}
        />
      )}
    </div>
  );
}

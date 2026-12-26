"use client";

import React, { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  ArrowDown,
  ArrowUp,
  CheckCircle2,
  Download,
  Edit3,
  Eye,
  EyeOff,
  HardHat,
  Package,
  Plus,
  Search,
  SlidersHorizontal,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import { BulkCsvImportModal } from "@/components/ui/BulkCsvImportModal";
import { downloadBulkCsv } from "@/controllers/bulkCsvController";
import {
  createConstructionStage,
  deleteConstructionStage,
  updateConstructionStage,
} from "@/controllers/constructionController";
import {
  createMaterial,
  deleteMaterial,
  fetchMaterials,
  updateMaterial,
} from "@/controllers/inventoryController";
import {
  createMasterOption,
  deleteMasterOption,
  optionsByCategory,
  updateMasterOption,
} from "@/controllers/masterController";
import {
  ConstructionStageItem,
  MasterCategory,
  MasterOption,
  MaterialItem,
  StageScope,
} from "@/models/models";
import { ApiError } from "@/utils/api";
import { ManageMasterLink, MasterTabId } from "@/components/ui/ManageMasterLink";

type TabId = MasterTabId;

interface TabMeta {
  id: TabId;
  label: string;
  hint: string;
  codeHint?: string;
  defaultSortOrder?: number;
}

const MASTER_TABS: TabMeta[] = [
  {
    id: "materials",
    label: "Materials List",
    hint: "Construction materials used in Material Budgets, Orders (PO), Gate Slips (GRN), and daily usage.",
  },
  {
    id: "stages",
    label: "Work Stages",
    hint: "Project and floor construction stages used in Daily Site Work and Work-Wise Payment Plans.",
  },
  {
    id: "contractor_trade",
    label: "Contractor Work Types",
    hint: "Work types selectable when adding contractors (e.g. Civil, Electrical, Plumbing).",
    codeHint: "e.g. paint_contractor",
  },
  {
    id: "unit_type",
    label: "Flat / Shop Types",
    hint: "Flat and shop types shown in Flats & Shops.",
    codeHint: "e.g. penthouse",
  },
  {
    id: "unit_facing",
    label: "Flat Facings",
    hint: "Direction / facing options shown on flats and filters.",
    codeHint: "e.g. Park Facing",
  },
  {
    id: "payment_mode",
    label: "Payment Modes",
    hint: "Payment methods selectable on Contractor, Supplier, and Buyer payments.",
    codeHint: "e.g. dd_demand_draft",
  },
  {
    id: "hold_duration",
    label: "Token Hold Hours",
    hint: "Hours before a token hold opens back up automatically (code must be hours, e.g. 96).",
    codeHint: "Whole hours (e.g. 96)",
  },
  {
    id: "gst_slab",
    label: "GST Rates (%)",
    hint: "GST percentages selectable on Buyer Price Sheets (code must be number, e.g. 12).",
    codeHint: "Percentage number (e.g. 12)",
  },
  {
    id: "material_category",
    label: "Material Groups",
    hint: "Material groups selectable in Materials List.",
    codeHint: "e.g. Waterproofing",
  },
  {
    id: "material_unit",
    label: "Material Units",
    hint: "Measurement units selectable in Materials List (Bag, Kg, Cft, etc.).",
    codeHint: "e.g. Drum",
  },
];

function slugifyCode(label: string, category: MasterCategory): string {
  const trimmed = label.trim();
  if (category === "hold_duration" || category === "gst_slab") {
    return trimmed.replace(/[^\d.]/g, "");
  }
  if (
    category === "unit_facing" ||
    category === "material_category" ||
    category === "material_unit"
  ) {
    return trimmed;
  }
  return trimmed
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

export function MastersCenterClient({
  initialOptions,
  initialMaterials,
  initialStages,
  initialTab = "materials",
}: {
  initialOptions: MasterOption[];
  initialMaterials: MaterialItem[];
  initialStages: ConstructionStageItem[];
  initialTab?: TabId;
}) {
  const router = useRouter();
  const [prevInitialTab, setPrevInitialTab] = useState<TabId>(initialTab);
  const [activeTab, setActiveTab] = useState<TabId>(initialTab);
  if (prevInitialTab !== initialTab) {
    setPrevInitialTab(initialTab);
    setActiveTab(initialTab);
  }
  const [options, setOptions] = useState<MasterOption[]>(initialOptions);
  const [materials, setMaterials] = useState<MaterialItem[]>(initialMaterials);
  const [stages, setStages] = useState<ConstructionStageItem[]>(initialStages);
  const [search, setSearch] = useState("");
  const [showInactive, setShowInactive] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Add/Edit Dropdown Option Modal
  const [optionModalMode, setOptionModalMode] = useState<
    "create" | "edit" | null
  >(null);
  const [editingOption, setEditingOption] = useState<MasterOption | null>(null);
  const [optCode, setOptCode] = useState("");
  const [optLabel, setOptLabel] = useState("");
  const [optDesc, setOptDesc] = useState("");
  const [optSortOrder, setOptSortOrder] = useState("100");
  const [codeTouched, setCodeTouched] = useState(false);

  // Add/Edit Material Modal
  const [matModalMode, setMatModalMode] = useState<"create" | "edit" | null>(
    null
  );
  const [showMatImportModal, setShowMatImportModal] = useState(false);
  const [downloadingMatCsv, setDownloadingMatCsv] = useState(false);
  const [editingMaterial, setEditingMaterial] = useState<MaterialItem | null>(
    null
  );
  const [matCode, setMatCode] = useState("");
  const [matName, setMatName] = useState("");
  const [matCategory, setMatCategory] = useState("");
  const [matUnit, setMatUnit] = useState("");
  const [matReorder, setMatReorder] = useState("0");
  const [matRefPrice, setMatRefPrice] = useState("");

  // Add/Edit Stage Modal
  const [stageModalMode, setStageModalMode] = useState<
    "create" | "edit" | null
  >(null);
  const [editingStage, setEditingStage] =
    useState<ConstructionStageItem | null>(null);
  const [stageName, setStageName] = useState("");
  const [stageScope, setStageScope] = useState<StageScope>("floor");
  const [stageOrder, setStageOrder] = useState("100");

  const activeTabMeta =
    MASTER_TABS.find((tab) => tab.id === activeTab) ?? MASTER_TABS[0];

  const activeMaterialCategories = useMemo(
    () => optionsByCategory(options, "material_category"),
    [options]
  );
  const activeMaterialUnits = useMemo(
    () => optionsByCategory(options, "material_unit"),
    [options]
  );

  const query = search.trim().toLowerCase();

  const filteredMaterials = useMemo(() => {
    return materials.filter((item) => {
      if (!showInactive && !item.is_active) return false;
      if (!query) return true;
      return (
        item.name.toLowerCase().includes(query) ||
        item.code.toLowerCase().includes(query) ||
        item.category.toLowerCase().includes(query) ||
        item.unit.toLowerCase().includes(query)
      );
    });
  }, [materials, showInactive, query]);

  const filteredStages = useMemo(() => {
    return [...stages]
      .sort((a, b) => a.sequence_order - b.sequence_order || a.id - b.id)
      .filter((item) => {
        if (!showInactive && !item.is_active) return false;
        if (!query) return true;
        return (
          item.name.toLowerCase().includes(query) ||
          item.scope.toLowerCase().includes(query)
        );
      });
  }, [stages, showInactive, query]);

  const currentCategoryOptions = useMemo(() => {
    if (activeTab === "materials" || activeTab === "stages") return [];
    return options
      .filter((item) => {
        if (item.category !== activeTab) return false;
        if (!showInactive && !item.is_active) return false;
        if (!query) return true;
        return (
          item.label.toLowerCase().includes(query) ||
          item.code.toLowerCase().includes(query) ||
          (item.description ?? "").toLowerCase().includes(query)
        );
      })
      .sort((a, b) => a.sort_order - b.sort_order || a.id - b.id);
  }, [options, activeTab, showInactive, query]);

  function clearFeedback() {
    setErrorMsg(null);
    setSuccessMsg(null);
  }

  function openAddModal() {
    clearFeedback();
    if (activeTab === "materials") {
      setEditingMaterial(null);
      setMatCode("");
      setMatName("");
      setMatCategory(activeMaterialCategories[0]?.code ?? "Civil");
      setMatUnit(activeMaterialUnits[0]?.code ?? "Bags");
      setMatReorder("50");
      setMatRefPrice("");
      setMatModalMode("create");
      return;
    }
    if (activeTab === "stages") {
      const maxSeq = stages.reduce(
        (acc, s) => Math.max(acc, s.sequence_order),
        0
      );
      setEditingStage(null);
      setStageName("");
      setStageScope("floor");
      setStageOrder(String(maxSeq + 10));
      setStageModalMode("create");
      return;
    }
    const existingForCat = options.filter((o) => o.category === activeTab);
    const maxSort = existingForCat.reduce(
      (acc, o) => Math.max(acc, o.sort_order),
      0
    );
    setEditingOption(null);
    setOptCode("");
    setOptLabel("");
    setOptDesc("");
    setOptSortOrder(String(maxSort + 10));
    setCodeTouched(false);
    setOptionModalMode("create");
  }

  async function handleSaveOption(e: React.FormEvent) {
    e.preventDefault();
    if (activeTab === "materials" || activeTab === "stages") return;
    clearFeedback();
    setBusyId("option-modal");
    try {
      const sortOrderNum = Number(optSortOrder) || 100;
      if (optionModalMode === "create") {
        const created = await createMasterOption({
          category: activeTab,
          code: optCode.trim(),
          label: optLabel.trim(),
          description: optDesc.trim() || null,
          sort_order: sortOrderNum,
        });
        setOptions((prev) => [...prev, created]);
        setSuccessMsg(`Added "${created.label}" to ${activeTabMeta.label}.`);
      } else if (editingOption) {
        const updated = await updateMasterOption(editingOption.id, {
          label: optLabel.trim(),
          description: optDesc.trim() || null,
          sort_order: sortOrderNum,
        });
        setOptions((prev) =>
          prev.map((o) => (o.id === updated.id ? updated : o))
        );
        setSuccessMsg(`Updated "${updated.label}".`);
      }
      setOptionModalMode(null);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to save option."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleToggleOption(item: MasterOption) {
    clearFeedback();
    setBusyId(`opt-${item.id}`);
    try {
      const updated = await updateMasterOption(item.id, {
        is_active: !item.is_active,
      });
      setOptions((prev) =>
        prev.map((o) => (o.id === updated.id ? updated : o))
      );
      setSuccessMsg(
        `${updated.label} is now ${updated.is_active ? "active" : "inactive"}.`
      );
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to update option."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleMoveOption(
    item: MasterOption,
    direction: "up" | "down"
  ) {
    clearFeedback();
    const list = currentCategoryOptions;
    const idx = list.findIndex((o) => o.id === item.id);
    const neighbor = direction === "up" ? list[idx - 1] : list[idx + 1];
    if (!neighbor) return;

    const newItemOrder =
      neighbor.sort_order === item.sort_order
        ? direction === "up"
          ? Math.max(0, item.sort_order - 5)
          : item.sort_order + 5
        : neighbor.sort_order;
    const newNeighborOrder = item.sort_order;

    setBusyId(`opt-${item.id}`);
    try {
      const [u1, u2] = await Promise.all([
        updateMasterOption(item.id, { sort_order: newItemOrder }),
        updateMasterOption(neighbor.id, { sort_order: newNeighborOrder }),
      ]);
      setOptions((prev) =>
        prev.map((o) => (o.id === u1.id ? u1 : o.id === u2.id ? u2 : o))
      );
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to reorder option."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleDeleteOption(item: MasterOption) {
    clearFeedback();
    setBusyId(`opt-${item.id}`);
    try {
      await deleteMasterOption(item.id);
      setOptions((prev) => prev.filter((o) => o.id !== item.id));
      setSuccessMsg(`Deleted "${item.label}".`);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to delete option."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleSaveMaterial(e: React.FormEvent) {
    e.preventDefault();
    clearFeedback();
    setBusyId("mat-modal");
    try {
      const reorder = Math.max(0, Number(matReorder) || 0);
      const trimmedRef = matRefPrice.trim();
      const parsedRef = trimmedRef === "" ? null : Number(trimmedRef);
      if (parsedRef !== null && (Number.isNaN(parsedRef) || parsedRef < 0)) {
        setErrorMsg("Reference unit price must be 0 or greater.");
        setBusyId(null);
        return;
      }
      if (matModalMode === "create") {
        const created = await createMaterial({
          code: matCode.trim().toUpperCase(),
          name: matName.trim(),
          category: matCategory,
          unit: matUnit,
          default_reorder_level: reorder,
          reference_unit_price: parsedRef,
        });
        setMaterials((prev) => [...prev, created]);
        setSuccessMsg(`Added material "${created.name}".`);
      } else if (editingMaterial) {
        const updated = await updateMaterial(editingMaterial.id, {
          name: matName.trim(),
          category: matCategory,
          unit: matUnit,
          default_reorder_level: reorder,
          reference_unit_price: parsedRef,
        });
        setMaterials((prev) =>
          prev.map((m) => (m.id === updated.id ? updated : m))
        );
        setSuccessMsg(`Updated material "${updated.name}".`);
      }
      setMatModalMode(null);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to save material."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleToggleMaterial(item: MaterialItem) {
    clearFeedback();
    setBusyId(`mat-${item.id}`);
    try {
      const updated = await updateMaterial(item.id, {
        is_active: !item.is_active,
      });
      setMaterials((prev) =>
        prev.map((m) => (m.id === updated.id ? updated : m))
      );
      setSuccessMsg(
        `${updated.name} is now ${updated.is_active ? "active" : "inactive"}.`
      );
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to update material."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleDeleteMaterial(item: MaterialItem) {
    clearFeedback();
    setBusyId(`mat-${item.id}`);
    try {
      await deleteMaterial(item.id);
      setMaterials((prev) => prev.filter((m) => m.id !== item.id));
      setSuccessMsg(`Deleted material "${item.name}".`);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to delete material."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleSaveStage(e: React.FormEvent) {
    e.preventDefault();
    clearFeedback();
    setBusyId("stage-modal");
    try {
      const seq = Math.max(1, Number(stageOrder) || 100);
      if (stageModalMode === "create") {
        const created = await createConstructionStage({
          name: stageName.trim(),
          scope: stageScope,
          sequence_order: seq,
        });
        setStages((prev) => [...prev, created]);
        setSuccessMsg(`Added construction stage "${created.name}".`);
      } else if (editingStage) {
        const updated = await updateConstructionStage(editingStage.id, {
          name: stageName.trim(),
          scope: stageScope,
          sequence_order: seq,
        });
        setStages((prev) =>
          prev.map((s) => (s.id === updated.id ? updated : s))
        );
        setSuccessMsg(`Updated construction stage "${updated.name}".`);
      }
      setStageModalMode(null);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to save stage."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleMoveStage(
    item: ConstructionStageItem,
    direction: "up" | "down"
  ) {
    clearFeedback();
    const list = filteredStages;
    const idx = list.findIndex((s) => s.id === item.id);
    const neighbor = direction === "up" ? list[idx - 1] : list[idx + 1];
    if (!neighbor) return;

    const newItemOrder =
      neighbor.sequence_order === item.sequence_order
        ? direction === "up"
          ? Math.max(1, item.sequence_order - 5)
          : item.sequence_order + 5
        : neighbor.sequence_order;
    const newNeighborOrder = item.sequence_order;

    setBusyId(`stage-${item.id}`);
    try {
      const [u1, u2] = await Promise.all([
        updateConstructionStage(item.id, { sequence_order: newItemOrder }),
        updateConstructionStage(neighbor.id, {
          sequence_order: newNeighborOrder,
        }),
      ]);
      setStages((prev) =>
        prev.map((s) => (s.id === u1.id ? u1 : s.id === u2.id ? u2 : s))
      );
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to reorder stage."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleToggleStage(item: ConstructionStageItem) {
    clearFeedback();
    setBusyId(`stage-${item.id}`);
    try {
      const updated = await updateConstructionStage(item.id, {
        is_active: !item.is_active,
      });
      setStages((prev) =>
        prev.map((s) => (s.id === updated.id ? updated : s))
      );
      setSuccessMsg(
        `${updated.name} is now ${updated.is_active ? "active" : "inactive"}.`
      );
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to update stage."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleDeleteStage(item: ConstructionStageItem) {
    clearFeedback();
    setBusyId(`stage-${item.id}`);
    try {
      await deleteConstructionStage(item.id);
      setStages((prev) => prev.filter((s) => s.id !== item.id));
      setSuccessMsg(`Deleted construction stage "${item.name}".`);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to delete stage."
      );
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-4">
      {/* Category Pills */}
      <div className="flex flex-wrap gap-2 rounded-2xl border border-spr-border bg-spr-surface p-3">
        {MASTER_TABS.map((tab) => {
          const isActive = tab.id === activeTab;
          const Icon =
            tab.id === "materials"
              ? Package
              : tab.id === "stages"
                ? HardHat
                : SlidersHorizontal;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => {
                setActiveTab(tab.id);
                setSearch("");
                clearFeedback();
                router.replace(`/masters?tab=${tab.id}`, { scroll: false });
              }}
              className={`inline-flex shrink-0 whitespace-nowrap items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-medium transition-colors ${
                isActive
                  ? "bg-spr-accent text-spr-text-inverse"
                  : "border border-spr-border bg-spr-subtle text-spr-text-secondary hover:text-spr-text-primary"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Feedback Banner */}
      {errorMsg ? (
        <div className="flex items-start gap-2 rounded-xl border border-spr-error/40 bg-spr-error/10 p-3 text-xs text-spr-error">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span className="flex-1">{errorMsg}</span>
          <button type="button" onClick={() => setErrorMsg(null)}>
            <X className="h-4 w-4" />
          </button>
        </div>
      ) : null}

      {successMsg ? (
        <div className="flex items-start gap-2 rounded-xl border border-spr-success/40 bg-spr-success/10 p-3 text-xs text-spr-success">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
          <span className="flex-1">{successMsg}</span>
          <button type="button" onClick={() => setSuccessMsg(null)}>
            <X className="h-4 w-4" />
          </button>
        </div>
      ) : null}

      {/* Toolbar */}
      <div className="flex flex-col gap-3 rounded-2xl border border-spr-border bg-spr-surface p-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h2 className="text-sm font-semibold">{activeTabMeta.label}</h2>
          <p className="text-xs text-spr-text-secondary">
            {activeTabMeta.hint}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-spr-text-muted" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search items..."
              className="rounded-lg border border-spr-border bg-spr-subtle py-1.5 pl-8 pr-3 text-xs text-spr-text-primary focus:outline-none"
            />
          </div>
          <button
            type="button"
            onClick={() => setShowInactive((v) => !v)}
            className="inline-flex shrink-0 whitespace-nowrap items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1.5 text-xs font-medium text-spr-text-secondary hover:text-spr-text-primary"
          >
            {showInactive ? (
              <Eye className="h-3.5 w-3.5" />
            ) : (
              <EyeOff className="h-3.5 w-3.5" />
            )}
            {showInactive ? "Showing All" : "Active Only"}
          </button>
          {activeTab === "materials" && (
            <>
              <button
                type="button"
                disabled={downloadingMatCsv}
                onClick={async () => {
                  clearFeedback();
                  setDownloadingMatCsv(true);
                  try {
                    await downloadBulkCsv("materials", false);
                  } catch (err) {
                    setErrorMsg(
                      err instanceof ApiError
                        ? err.message
                        : "Failed to download materials CSV."
                    );
                  } finally {
                    setDownloadingMatCsv(false);
                  }
                }}
                className="inline-flex shrink-0 whitespace-nowrap items-center gap-1 rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs font-medium text-spr-text-primary hover:bg-spr-subtle disabled:opacity-60"
              >
                <Download className="h-3.5 w-3.5 text-spr-accent" />
                Download CSV
              </button>
              <button
                type="button"
                onClick={() => {
                  clearFeedback();
                  setShowMatImportModal(true);
                }}
                className="inline-flex shrink-0 whitespace-nowrap items-center gap-1 rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs font-medium text-spr-text-primary hover:bg-spr-subtle"
              >
                <Upload className="h-3.5 w-3.5 text-spr-accent" />
                Upload CSV
              </button>
            </>
          )}
          <button
            type="button"
            onClick={openAddModal}
            className="inline-flex shrink-0 whitespace-nowrap items-center gap-1 rounded-lg bg-spr-accent px-3 py-1.5 text-xs font-medium text-spr-text-inverse hover:bg-spr-accent-hover"
          >
            <Plus className="h-3.5 w-3.5" />
            Add New
          </button>
        </div>
      </div>

      {/* Materials Table */}
      {activeTab === "materials" ? (
        <div className="overflow-x-auto rounded-2xl border border-spr-border bg-spr-surface">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-spr-border bg-spr-subtle text-spr-text-secondary">
              <tr>
                <th className="px-4 py-2.5 font-medium">Code</th>
                <th className="px-4 py-2.5 font-medium">Material Name</th>
                <th className="px-4 py-2.5 font-medium">Category</th>
                <th className="px-4 py-2.5 font-medium">Unit</th>
                <th className="px-4 py-2.5 font-medium">Reorder Level</th>
                <th className="px-4 py-2.5 font-medium">Ref. Unit Price</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-spr-border">
              {filteredMaterials.map((item) => (
                <tr key={item.id} className="hover:bg-spr-subtle/50">
                  <td className="px-4 py-2.5 font-mono font-medium">
                    {item.code}
                  </td>
                  <td className="px-4 py-2.5 font-medium">{item.name}</td>
                  <td className="px-4 py-2.5 text-spr-text-secondary">
                    {item.category}
                  </td>
                  <td className="px-4 py-2.5 text-spr-text-secondary">
                    {item.unit}
                  </td>
                  <td className="px-4 py-2.5">
                    {item.default_reorder_level} {item.unit}
                  </td>
                  <td className="px-4 py-2.5 font-mono tabular-nums text-spr-text-primary">
                    {item.reference_unit_price !== null &&
                    item.reference_unit_price !== undefined
                      ? `₹${item.reference_unit_price.toLocaleString("en-IN")} / ${item.unit}`
                      : "—"}
                  </td>
                  <td className="px-4 py-2.5">
                    <span
                      className={`inline-flex rounded-full px-2 py-0.5 text-[11px] font-medium ${
                        item.is_active
                          ? "bg-spr-success/15 text-spr-success"
                          : "bg-spr-subtle text-spr-text-muted"
                      }`}
                    >
                      {item.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <div className="inline-flex items-center gap-1">
                      <button
                        type="button"
                        disabled={busyId === `mat-${item.id}`}
                        onClick={() => {
                          clearFeedback();
                          setEditingMaterial(item);
                          setMatCode(item.code);
                          setMatName(item.name);
                          setMatCategory(item.category);
                          setMatUnit(item.unit);
                          setMatReorder(String(item.default_reorder_level));
                          setMatRefPrice(
                            item.reference_unit_price !== null &&
                              item.reference_unit_price !== undefined
                              ? String(item.reference_unit_price)
                              : ""
                          );
                          setMatModalMode("edit");
                        }}
                        title="Edit material"
                        className="rounded-md border border-spr-border p-1 text-spr-text-secondary hover:bg-spr-subtle hover:text-spr-text-primary"
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        disabled={busyId === `mat-${item.id}`}
                        onClick={() => handleToggleMaterial(item)}
                        title={item.is_active ? "Deactivate" : "Activate"}
                        className="rounded-md border border-spr-border px-2 py-1 text-[11px] text-spr-text-secondary hover:bg-spr-subtle hover:text-spr-text-primary"
                      >
                        {item.is_active ? "Deactivate" : "Activate"}
                      </button>
                      <button
                        type="button"
                        disabled={busyId === `mat-${item.id}`}
                        onClick={() => handleDeleteMaterial(item)}
                        title="Delete unused material"
                        className="rounded-md border border-spr-border p-1 text-spr-error hover:bg-spr-error/10"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {filteredMaterials.length === 0 ? (
                <tr>
                  <td
                    colSpan={7}
                    className="px-4 py-6 text-center text-spr-text-secondary"
                  >
                    No matching materials found.
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      ) : null}

      {/* Construction Stages Table */}
      {activeTab === "stages" ? (
        <div className="overflow-x-auto rounded-2xl border border-spr-border bg-spr-surface">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-spr-border bg-spr-subtle text-spr-text-secondary">
              <tr>
                <th className="px-4 py-2.5 font-medium">Order</th>
                <th className="px-4 py-2.5 font-medium">Stage Name</th>
                <th className="px-4 py-2.5 font-medium">Scope</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-spr-border">
              {filteredStages.map((item, idx) => (
                <tr key={item.id} className="hover:bg-spr-subtle/50">
                  <td className="px-4 py-2.5 font-mono text-spr-text-secondary">
                    {item.sequence_order}
                  </td>
                  <td className="px-4 py-2.5 font-medium">{item.name}</td>
                  <td className="px-4 py-2.5 text-spr-text-secondary">
                    {item.scope === "project" ? "Project-Wide" : "Per Floor"}
                  </td>
                  <td className="px-4 py-2.5">
                    <span
                      className={`inline-flex rounded-full px-2 py-0.5 text-[11px] font-medium ${
                        item.is_active
                          ? "bg-spr-success/15 text-spr-success"
                          : "bg-spr-subtle text-spr-text-muted"
                      }`}
                    >
                      {item.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <div className="inline-flex items-center gap-1">
                      <button
                        type="button"
                        disabled={idx === 0 || busyId === `stage-${item.id}`}
                        onClick={() => handleMoveStage(item, "up")}
                        title="Move up"
                        className="rounded-md border border-spr-border p-1 text-spr-text-secondary hover:bg-spr-subtle disabled:opacity-40"
                      >
                        <ArrowUp className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        disabled={
                          idx === filteredStages.length - 1 ||
                          busyId === `stage-${item.id}`
                        }
                        onClick={() => handleMoveStage(item, "down")}
                        title="Move down"
                        className="rounded-md border border-spr-border p-1 text-spr-text-secondary hover:bg-spr-subtle disabled:opacity-40"
                      >
                        <ArrowDown className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        disabled={busyId === `stage-${item.id}`}
                        onClick={() => {
                          clearFeedback();
                          setEditingStage(item);
                          setStageName(item.name);
                          setStageScope(item.scope);
                          setStageOrder(String(item.sequence_order));
                          setStageModalMode("edit");
                        }}
                        title="Edit stage"
                        className="rounded-md border border-spr-border p-1 text-spr-text-secondary hover:bg-spr-subtle hover:text-spr-text-primary"
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        disabled={busyId === `stage-${item.id}`}
                        onClick={() => handleToggleStage(item)}
                        className="rounded-md border border-spr-border px-2 py-1 text-[11px] text-spr-text-secondary hover:bg-spr-subtle hover:text-spr-text-primary"
                      >
                        {item.is_active ? "Deactivate" : "Activate"}
                      </button>
                      <button
                        type="button"
                        disabled={busyId === `stage-${item.id}`}
                        onClick={() => handleDeleteStage(item)}
                        title="Delete unused stage"
                        className="rounded-md border border-spr-border p-1 text-spr-error hover:bg-spr-error/10"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {filteredStages.length === 0 ? (
                <tr>
                  <td
                    colSpan={5}
                    className="px-4 py-6 text-center text-spr-text-secondary"
                  >
                    No construction stages found.
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      ) : null}

      {/* Configurable Dropdown Options Table */}
      {activeTab !== "materials" && activeTab !== "stages" ? (
        <div className="overflow-x-auto rounded-2xl border border-spr-border bg-spr-surface">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-spr-border bg-spr-subtle text-spr-text-secondary">
              <tr>
                <th className="px-4 py-2.5 font-medium">Order</th>
                <th className="px-4 py-2.5 font-medium">Display Label</th>
                <th className="px-4 py-2.5 font-medium">Code / Value</th>
                <th className="px-4 py-2.5 font-medium">Description</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-spr-border">
              {currentCategoryOptions.map((item, idx) => (
                <tr key={item.id} className="hover:bg-spr-subtle/50">
                  <td className="px-4 py-2.5 font-mono text-spr-text-secondary">
                    {item.sort_order}
                  </td>
                  <td className="px-4 py-2.5 font-medium">{item.label}</td>
                  <td className="px-4 py-2.5 font-mono text-spr-text-secondary">
                    {item.code}
                  </td>
                  <td className="px-4 py-2.5 text-spr-text-secondary">
                    {item.description ?? "—"}
                  </td>
                  <td className="px-4 py-2.5">
                    <span
                      className={`inline-flex rounded-full px-2 py-0.5 text-[11px] font-medium ${
                        item.is_active
                          ? "bg-spr-success/15 text-spr-success"
                          : "bg-spr-subtle text-spr-text-muted"
                      }`}
                    >
                      {item.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <div className="inline-flex items-center gap-1">
                      <button
                        type="button"
                        disabled={idx === 0 || busyId === `opt-${item.id}`}
                        onClick={() => handleMoveOption(item, "up")}
                        title="Move up"
                        className="rounded-md border border-spr-border p-1 text-spr-text-secondary hover:bg-spr-subtle disabled:opacity-40"
                      >
                        <ArrowUp className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        disabled={
                          idx === currentCategoryOptions.length - 1 ||
                          busyId === `opt-${item.id}`
                        }
                        onClick={() => handleMoveOption(item, "down")}
                        title="Move down"
                        className="rounded-md border border-spr-border p-1 text-spr-text-secondary hover:bg-spr-subtle disabled:opacity-40"
                      >
                        <ArrowDown className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        disabled={busyId === `opt-${item.id}`}
                        onClick={() => {
                          clearFeedback();
                          setEditingOption(item);
                          setOptCode(item.code);
                          setOptLabel(item.label);
                          setOptDesc(item.description ?? "");
                          setOptSortOrder(String(item.sort_order));
                          setCodeTouched(true);
                          setOptionModalMode("edit");
                        }}
                        title="Edit option"
                        className="rounded-md border border-spr-border p-1 text-spr-text-secondary hover:bg-spr-subtle hover:text-spr-text-primary"
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        disabled={busyId === `opt-${item.id}`}
                        onClick={() => handleToggleOption(item)}
                        className="rounded-md border border-spr-border px-2 py-1 text-[11px] text-spr-text-secondary hover:bg-spr-subtle hover:text-spr-text-primary"
                      >
                        {item.is_active ? "Deactivate" : "Activate"}
                      </button>
                      <button
                        type="button"
                        disabled={busyId === `opt-${item.id}`}
                        onClick={() => handleDeleteOption(item)}
                        title="Delete unused option"
                        className="rounded-md border border-spr-border p-1 text-spr-error hover:bg-spr-error/10"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {currentCategoryOptions.length === 0 ? (
                <tr>
                  <td
                    colSpan={6}
                    className="px-4 py-6 text-center text-spr-text-secondary"
                  >
                    No options found in this category.
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      ) : null}

      {/* Add/Edit MasterOption Modal */}
      {optionModalMode &&
      activeTab !== "materials" &&
      activeTab !== "stages" ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="master-option-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/60 p-4"
        >
          <div className="w-full max-w-md rounded-2xl border border-spr-border bg-spr-surface p-5 shadow-xl">
            <div className="mb-4 flex items-center justify-between">
              <h3 id="master-option-modal-title" className="text-sm font-semibold">
                {optionModalMode === "create"
                  ? `Add ${activeTabMeta.label} Option`
                  : `Edit ${activeTabMeta.label} Option`}
              </h3>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setOptionModalMode(null)}
              >
                <X className="h-4 w-4 text-spr-text-secondary" />
              </button>
            </div>
            <form onSubmit={handleSaveOption} className="space-y-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                  Display Label *
                </label>
                <input
                  type="text"
                  required
                  value={optLabel}
                  onChange={(e) => {
                    const nextLabel = e.target.value;
                    setOptLabel(nextLabel);
                    if (optionModalMode === "create" && !codeTouched) {
                      setOptCode(slugifyCode(nextLabel, activeTab));
                    }
                  }}
                  placeholder="User-facing dropdown text"
                  className="w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                  Code / Stored Value *{" "}
                  {optionModalMode === "edit" ? "(read-only)" : ""}
                </label>
                <input
                  type="text"
                  required
                  disabled={optionModalMode === "edit"}
                  value={optCode}
                  onChange={(e) => {
                    setCodeTouched(true);
                    setOptCode(e.target.value);
                  }}
                  placeholder={activeTabMeta.codeHint ?? "unique_code"}
                  className="w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 font-mono text-xs text-spr-text-primary focus:outline-none disabled:opacity-60"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                    Sort Order
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={10000}
                    value={optSortOrder}
                    onChange={(e) => setOptSortOrder(e.target.value)}
                    className="w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                    Description
                  </label>
                  <input
                    type="text"
                    value={optDesc}
                    onChange={(e) => setOptDesc(e.target.value)}
                    placeholder="Optional note"
                    className="w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setOptionModalMode(null)}
                  className="rounded-lg border border-spr-border px-3 py-1.5 text-xs font-medium text-spr-text-secondary hover:bg-spr-subtle"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={busyId === "option-modal"}
                  className="rounded-lg bg-spr-accent px-4 py-1.5 text-xs font-medium text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
                >
                  {busyId === "option-modal" ? "Saving..." : "Save Option"}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {/* Add/Edit Material Modal */}
      {matModalMode ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="master-material-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/60 p-4"
        >
          <div className="w-full max-w-md rounded-2xl border border-spr-border bg-spr-surface p-5 shadow-xl">
            <div className="mb-4 flex items-center justify-between">
              <h3 id="master-material-modal-title" className="text-sm font-semibold">
                {matModalMode === "create" ? "Add Material" : "Edit Material"}
              </h3>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setMatModalMode(null)}
              >
                <X className="h-4 w-4 text-spr-text-secondary" />
              </button>
            </div>
            <form onSubmit={handleSaveMaterial} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                    Code * {matModalMode === "edit" ? "(read-only)" : ""}
                  </label>
                  <input
                    type="text"
                    required
                    disabled={matModalMode === "edit"}
                    value={matCode}
                    onChange={(e) => setMatCode(e.target.value)}
                    placeholder="e.g. MAT-15"
                    className="w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 font-mono text-xs text-spr-text-primary focus:outline-none disabled:opacity-60"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                    Default Reorder Level
                  </label>
                  <input
                    type="number"
                    min={0}
                    step="1"
                    value={matReorder}
                    onChange={(e) => setMatReorder(e.target.value)}
                    className="w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                  Reference Unit Price (₹) — optional
                </label>
                <input
                  type="number"
                  min={0}
                  step="0.01"
                  value={matRefPrice}
                  onChange={(e) => setMatRefPrice(e.target.value)}
                  onWheel={(e) => e.currentTarget.blur()}
                  placeholder="e.g. 390 (lumpsum estimate per unit)"
                  className="no-spinner w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
                />
                <p className="mt-1 text-[11px] text-spr-text-muted">
                  For reference only when setting Material Budgets or raising Material Orders.
                </p>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                  Material Name *
                </label>
                <input
                  type="text"
                  required
                  value={matName}
                  onChange={(e) => setMatName(e.target.value)}
                  placeholder="e.g. Dr. Fixit Waterproofing Compound"
                  className="w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
                />
              </div>
              <div className="grid grid-cols-1 items-end gap-3 sm:grid-cols-2">
                <div>
                  <div className="mb-1 flex items-center justify-between gap-2">
                    <label className="block text-xs font-medium text-spr-text-secondary">
                      Category *
                    </label>
                    <ManageMasterLink
                      tab="material_category"
                      isOwner
                      onClick={() => {
                        setMatModalMode(null);
                        setActiveTab("material_category");
                      }}
                    />
                  </div>
                  <select
                    value={matCategory}
                    onChange={(e) => setMatCategory(e.target.value)}
                    className="h-9 w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
                  >
                    {activeMaterialCategories.map((c) => (
                      <option key={c.code} value={c.code}>
                        {c.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <div className="mb-1 flex items-center justify-between gap-2">
                    <label className="block text-xs font-medium text-spr-text-secondary">
                      Unit *
                    </label>
                    <ManageMasterLink
                      tab="material_unit"
                      isOwner
                      onClick={() => {
                        setMatModalMode(null);
                        setActiveTab("material_unit");
                      }}
                    />
                  </div>
                  <select
                    value={matUnit}
                    onChange={(e) => setMatUnit(e.target.value)}
                    className="h-9 w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
                  >
                    {activeMaterialUnits.map((u) => (
                      <option key={u.code} value={u.code}>
                        {u.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setMatModalMode(null)}
                  className="rounded-lg border border-spr-border px-3 py-1.5 text-xs font-medium text-spr-text-secondary hover:bg-spr-subtle"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={busyId === "mat-modal"}
                  className="rounded-lg bg-spr-accent px-4 py-1.5 text-xs font-medium text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
                >
                  {busyId === "mat-modal" ? "Saving..." : "Save Material"}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {/* Add/Edit Stage Modal */}
      {stageModalMode ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="master-stage-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/60 p-4"
        >
          <div className="w-full max-w-md rounded-2xl border border-spr-border bg-spr-surface p-5 shadow-xl">
            <div className="mb-4 flex items-center justify-between">
              <h3 id="master-stage-modal-title" className="text-sm font-semibold">
                {stageModalMode === "create"
                  ? "Add Construction Stage"
                  : "Edit Construction Stage"}
              </h3>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setStageModalMode(null)}
              >
                <X className="h-4 w-4 text-spr-text-secondary" />
              </button>
            </div>
            <form onSubmit={handleSaveStage} className="space-y-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                  Stage Name *
                </label>
                <input
                  type="text"
                  required
                  value={stageName}
                  onChange={(e) => setStageName(e.target.value)}
                  placeholder="e.g. False Ceiling & Gypsum"
                  className="w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
                />
              </div>
              <div className="grid grid-cols-1 items-end gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                    Scope *
                  </label>
                  <select
                    value={stageScope}
                    onChange={(e) =>
                      setStageScope(e.target.value as StageScope)
                    }
                    className="h-9 w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
                  >
                    <option value="floor">Per Floor</option>
                    <option value="project">Project-Wide</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                    Sequence Order
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={1000}
                    value={stageOrder}
                    onChange={(e) => setStageOrder(e.target.value)}
                    onWheel={(e) => e.currentTarget.blur()}
                    className="no-spinner h-9 w-full rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setStageModalMode(null)}
                  className="rounded-lg border border-spr-border px-3 py-1.5 text-xs font-medium text-spr-text-secondary hover:bg-spr-subtle"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={busyId === "stage-modal"}
                  className="rounded-lg bg-spr-accent px-4 py-1.5 text-xs font-medium text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
                >
                  {busyId === "stage-modal" ? "Saving..." : "Save Stage"}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {showMatImportModal && (
        <BulkCsvImportModal
          kind="materials"
          title="Upload Materials List (CSV)"
          description="Upload construction materials in bulk. Leave the code column blank to auto-generate codes. Categories and Units must match active Settings lists."
          onClose={() => setShowMatImportModal(false)}
          onImported={async () => {
            const refreshed = await fetchMaterials(undefined, true);
            setMaterials(refreshed);
            setSuccessMsg("Materials list updated from CSV.");
          }}
        />
      )}
    </div>
  );
}

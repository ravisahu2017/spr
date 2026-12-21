"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowRight,
  ChevronDown,
  Edit3,
  Eye,
  EyeOff,
  HelpCircle,
  Plus,
  Search,
  X,
} from "lucide-react";
import { createFaq, fetchFaqs, updateFaq } from "@/controllers/faqController";
import { FaqItem, FaqModule, UserRole } from "@/models/models";
import { ApiError } from "@/utils/api";

const MODULE_LABELS: Record<FaqModule, string> = {
  projects: "Projects",
  construction: "Daily Site Work",
  inventory: "Site Material & Stock",
  contractors: "Contractors",
  vendors: "Material Suppliers",
  unit_sales: "Flats & Shops",
  collections: "Buyer Payments",
  documents: "Legal Documents",
  staff: "Staff & Roles",
  account: "Account & Help",
};

const ROLE_LABELS: Record<UserRole, string> = {
  owner: "Owner",
  project_owner: "Project Owner",
  site_engineer: "Site Engineer",
  accounts_sales: "Accounts & Sales",
};

const ACTION_ROUTE_OPTIONS: Array<{ value: string; label: string }> = [
  { value: "", label: "No direct page link" },
  { value: "/dashboard", label: "Home (/dashboard)" },
  { value: "/projects", label: "Projects (/projects)" },
  { value: "/construction", label: "Daily Site Work (/construction)" },
  { value: "/inventory", label: "Site Material & Stock (/inventory)" },
  { value: "/contractors", label: "Contractors (/contractors)" },
  { value: "/vendors", label: "Material Suppliers (/vendors)" },
  { value: "/inventory-sales", label: "Flats & Shops (/inventory-sales)" },
  { value: "/collections", label: "Buyer Payments (/collections)" },
  { value: "/documents", label: "Legal Documents (/documents)" },
  { value: "/notifications", label: "WhatsApp & SMS (/notifications)" },
  { value: "/masters", label: "Settings & Lists (/masters)" },
  { value: "/users", label: "Staff & Roles (/users)" },
];

export function FaqCenterClient({
  initialFaqs,
  userRole,
}: {
  initialFaqs: FaqItem[];
  userRole: UserRole;
}) {
  const isOwner = userRole === "owner";
  const [faqs, setFaqs] = useState<FaqItem[]>(initialFaqs);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedModule, setSelectedModule] = useState<"all" | FaqModule>(
    "all"
  );
  const [showInactive, setShowInactive] = useState(false);
  const [expandedId, setExpandedId] = useState<number | null>(
    initialFaqs[0]?.id ?? null
  );
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  // Owner Create / Edit Modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState<FaqItem | null>(null);
  const [fQuestion, setFQuestion] = useState("");
  const [fSummary, setFSummary] = useState("");
  const [fStepsText, setFStepsText] = useState("");
  const [fModule, setFModule] = useState<FaqModule>("construction");
  const [fRoles, setFRoles] = useState<UserRole[]>([
    "owner",
    "site_engineer",
    "accounts_sales",
  ]);
  const [fActionRoute, setFActionRoute] = useState("");
  const [fActionLabel, setFActionLabel] = useState("");
  const [fKeywords, setFKeywords] = useState("");
  const [fSortOrder, setFSortOrder] = useState("100");

  const visibleBaseFaqs = useMemo(
    () =>
      faqs.filter((item) => (isOwner && showInactive ? true : item.is_active)),
    [faqs, isOwner, showInactive]
  );

  const availableModules = useMemo(() => {
    const present = new Set<FaqModule>();
    for (const item of visibleBaseFaqs) {
      present.add(item.module);
    }
    return (Object.keys(MODULE_LABELS) as FaqModule[]).filter((m) =>
      present.has(m)
    );
  }, [visibleBaseFaqs]);

  const filteredFaqs = useMemo(() => {
    const terms = searchQuery.trim().toLowerCase().split(/\s+/).filter(Boolean);
    return visibleBaseFaqs.filter((item) => {
      if (selectedModule !== "all" && item.module !== selectedModule) {
        return false;
      }
      if (terms.length > 0) {
        const hay = [
          item.question,
          item.answer_summary,
          item.keywords ?? "",
          MODULE_LABELS[item.module],
          ...item.steps,
        ]
          .join(" ")
          .toLowerCase();
        if (!terms.every((t) => hay.includes(t))) return false;
      }
      return true;
    });
  }, [visibleBaseFaqs, selectedModule, searchQuery]);

  const reloadFaqs = async () => {
    try {
      const latest = await fetchFaqs({ includeInactive: isOwner });
      setFaqs(latest);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to refresh FAQs."
      );
    }
  };

  const openCreateModal = () => {
    setEditingItem(null);
    setFQuestion("");
    setFSummary("");
    setFStepsText("");
    setFModule("construction");
    setFRoles(["owner", "site_engineer", "accounts_sales"]);
    setFActionRoute("");
    setFActionLabel("");
    setFKeywords("");
    setFSortOrder("100");
    setError(null);
    setModalOpen(true);
  };

  const openEditModal = (item: FaqItem) => {
    setEditingItem(item);
    setFQuestion(item.question);
    setFSummary(item.answer_summary);
    setFStepsText(item.steps.join("\n"));
    setFModule(item.module);
    setFRoles(item.target_roles);
    setFActionRoute(item.action_route ?? "");
    setFActionLabel(item.action_label ?? "");
    setFKeywords(item.keywords ?? "");
    setFSortOrder(String(item.sort_order));
    setError(null);
    setModalOpen(true);
  };

  const toggleRole = (role: UserRole) => {
    setFRoles((prev) =>
      prev.includes(role) ? prev.filter((r) => r !== role) : [...prev, role]
    );
  };

  const handleSaveFaq = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!fRoles.length) {
      setError("Select at least one target role.");
      return;
    }
    setSaving(true);
    setError(null);
    const steps = fStepsText
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);

    try {
      if (editingItem) {
        await updateFaq(editingItem.id, {
          question: fQuestion.trim(),
          answer_summary: fSummary.trim(),
          steps,
          module: fModule,
          target_roles: fRoles,
          action_route: fActionRoute || null,
          action_label: fActionRoute
            ? fActionLabel.trim() || `Go to ${MODULE_LABELS[fModule]}`
            : null,
          keywords: fKeywords.trim() || null,
          sort_order: Number(fSortOrder) || 100,
        });
      } else {
        const created = await createFaq({
          question: fQuestion.trim(),
          answer_summary: fSummary.trim(),
          steps,
          module: fModule,
          target_roles: fRoles,
          action_route: fActionRoute || null,
          action_label: fActionRoute
            ? fActionLabel.trim() || `Go to ${MODULE_LABELS[fModule]}`
            : null,
          keywords: fKeywords.trim() || null,
          sort_order: Number(fSortOrder) || 100,
        });
        setExpandedId(created.id);
      }
      setModalOpen(false);
      await reloadFaqs();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to save FAQ entry."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleToggleActive = async (item: FaqItem) => {
    setSaving(true);
    setError(null);
    try {
      await updateFaq(item.id, { is_active: !item.is_active });
      await reloadFaqs();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to update FAQ status."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 rounded-2xl border border-spr-border bg-spr-surface p-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-spr-accent">
            <HelpCircle className="h-4 w-4" />
            <span>Action Guide · {ROLE_LABELS[userRole]}</span>
          </div>
          <h1 className="mt-1 text-xl font-bold text-spr-text-primary">
            Help &amp; Simple Step-by-Step Guide
          </h1>
          <p className="text-sm text-spr-text-secondary">
            Easy step-by-step instructions for every task with direct links to
            each screen.
          </p>
        </div>

        {isOwner && (
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => setShowInactive((prev) => !prev)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs font-semibold text-spr-text-primary hover:bg-spr-elevated"
            >
              {showInactive ? (
                <EyeOff className="h-3.5 w-3.5" />
              ) : (
                <Eye className="h-3.5 w-3.5" />
              )}
              <span>{showInactive ? "Hide Inactive" : "Show Inactive"}</span>
            </button>
            <button
              type="button"
              onClick={openCreateModal}
              className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-4 py-2 text-sm font-semibold text-spr-text-inverse hover:bg-spr-accent-hover"
            >
              <Plus className="h-4 w-4" />
              <span>Add FAQ</span>
            </button>
          </div>
        )}
      </div>

      {error && !modalOpen && (
        <div className="flex items-center gap-2 rounded-xl border border-spr-error/40 bg-spr-error/10 px-4 py-3 text-sm text-spr-error">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Search & Module Filter */}
      <div className="space-y-3 rounded-2xl border border-spr-border bg-spr-surface p-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-spr-text-muted" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search an action (e.g. challan, GRN, cost sheet, demand letter, BBA, hold expiry)..."
            className="w-full rounded-xl border border-spr-border bg-spr-page py-2.5 pl-10 pr-10 text-sm text-spr-text-primary placeholder:text-spr-text-muted focus:border-spr-accent focus:outline-none"
          />
          {searchQuery && (
            <button
              type="button"
              onClick={() => setSearchQuery("")}
              aria-label="Clear search"
              className="absolute right-3 top-2.5 rounded-md p-1 text-spr-text-muted hover:bg-spr-subtle"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setSelectedModule("all")}
            className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
              selectedModule === "all"
                ? "bg-spr-inverse text-spr-text-inverse"
                : "bg-spr-subtle text-spr-text-secondary hover:text-spr-text-primary"
            }`}
          >
            All ({visibleBaseFaqs.length})
          </button>
          {availableModules.map((mod) => {
            const count = visibleBaseFaqs.filter(
              (f) => f.module === mod
            ).length;
            return (
              <button
                key={mod}
                type="button"
                onClick={() => setSelectedModule(mod)}
                className={`rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                  selectedModule === mod
                    ? "bg-spr-inverse text-spr-text-inverse"
                    : "bg-spr-subtle text-spr-text-secondary hover:text-spr-text-primary"
                }`}
              >
                {MODULE_LABELS[mod]} ({count})
              </button>
            );
          })}
        </div>
      </div>

      {/* Accordion FAQ List */}
      <div className="space-y-3">
        {filteredFaqs.length === 0 ? (
          <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center">
            <HelpCircle className="mx-auto h-8 w-8 text-spr-text-muted" />
            <p className="mt-2 text-sm font-semibold text-spr-text-primary">
              No matching guides found
            </p>
            <p className="mt-1 text-xs text-spr-text-secondary">
              Try a different keyword or clear the module filter.
            </p>
            {(searchQuery || selectedModule !== "all") && (
              <button
                type="button"
                onClick={() => {
                  setSearchQuery("");
                  setSelectedModule("all");
                }}
                className="mt-3 rounded-xl border border-spr-border bg-spr-subtle px-3.5 py-1.5 text-xs font-semibold text-spr-text-primary"
              >
                Clear filters
              </button>
            )}
          </div>
        ) : (
          filteredFaqs.map((item) => {
            const isOpen = expandedId === item.id;
            return (
              <div
                key={item.id}
                className={`overflow-hidden rounded-2xl border bg-spr-surface transition ${
                  item.is_active
                    ? "border-spr-border"
                    : "border-spr-warning/40 opacity-75"
                }`}
              >
                <button
                  type="button"
                  aria-expanded={isOpen}
                  onClick={() => setExpandedId(isOpen ? null : item.id)}
                  className="flex w-full items-start justify-between gap-4 p-4 text-left hover:bg-spr-elevated sm:p-5"
                >
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-lg bg-spr-subtle px-2 py-0.5 text-[11px] font-semibold text-spr-text-secondary">
                        {MODULE_LABELS[item.module]}
                      </span>
                      {!item.is_active && (
                        <span className="rounded-lg bg-spr-warning/15 px-2 py-0.5 text-[11px] font-semibold text-spr-warning">
                          Inactive
                        </span>
                      )}
                    </div>
                    <h2 className="text-sm font-bold text-spr-text-primary sm:text-base">
                      {item.question}
                    </h2>
                  </div>
                  <ChevronDown
                    className={`mt-1 h-5 w-5 shrink-0 text-spr-text-muted transition-transform ${
                      isOpen ? "rotate-180" : ""
                    }`}
                  />
                </button>

                {isOpen && (
                  <div className="space-y-4 border-t border-spr-border bg-spr-page/60 p-4 sm:p-5">
                    <p className="text-sm text-spr-text-secondary">
                      {item.answer_summary}
                    </p>

                    {item.steps.length > 0 && (
                      <ol className="space-y-2">
                        {item.steps.map((step, idx) => (
                          <li
                            key={`${item.id}-step-${idx}`}
                            className="flex items-start gap-2.5 text-sm text-spr-text-primary"
                          >
                            <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-spr-accent/15 text-xs font-bold text-spr-accent">
                              {idx + 1}
                            </span>
                            <span>{step}</span>
                          </li>
                        ))}
                      </ol>
                    )}

                    <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                      <div>
                        {item.action_route && (
                          <Link
                            href={item.action_route}
                            className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-4 py-2 text-xs font-semibold text-spr-text-inverse hover:bg-spr-accent-hover"
                          >
                            <span>
                              {item.action_label ||
                                `Go to ${MODULE_LABELS[item.module]}`}
                            </span>
                            <ArrowRight className="h-3.5 w-3.5" />
                          </Link>
                        )}
                      </div>

                      {isOwner && (
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-[11px] text-spr-text-muted">
                            Roles:{" "}
                            {item.target_roles
                              .map((r) => ROLE_LABELS[r])
                              .join(", ")}
                          </span>
                          <button
                            type="button"
                            onClick={() => openEditModal(item)}
                            className="inline-flex items-center gap-1 rounded-xl border border-spr-border bg-spr-surface px-3 py-1.5 text-xs font-semibold text-spr-text-primary hover:bg-spr-subtle"
                          >
                            <Edit3 className="h-3.5 w-3.5" />
                            <span>Edit</span>
                          </button>
                          <button
                            type="button"
                            disabled={saving}
                            onClick={() => handleToggleActive(item)}
                            className="rounded-xl border border-spr-border bg-spr-surface px-3 py-1.5 text-xs font-semibold text-spr-text-secondary hover:bg-spr-subtle disabled:opacity-50"
                          >
                            {item.is_active ? "Deactivate" : "Activate"}
                          </button>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>

      {/* Owner Create / Edit FAQ Modal */}
      {modalOpen && isOwner && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="faq-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/60 p-4"
        >
          <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-spr-border bg-spr-surface p-6 shadow-xl">
            <div className="flex items-center justify-between border-b border-spr-border pb-3">
              <h2
                id="faq-modal-title"
                className="text-lg font-bold text-spr-text-primary"
              >
                {editingItem ? "Edit FAQ Guide" : "Add Custom SOP / FAQ"}
              </h2>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setModalOpen(false)}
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

            <form onSubmit={handleSaveFaq} className="mt-4 space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-spr-text-secondary">
                  Question *
                </label>
                <input
                  type="text"
                  required
                  minLength={5}
                  value={fQuestion}
                  onChange={(e) => setFQuestion(e.target.value)}
                  placeholder="How do I...?"
                  className="mt-1 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-spr-text-secondary">
                  Short Answer *
                </label>
                <textarea
                  rows={2}
                  required
                  minLength={5}
                  value={fSummary}
                  onChange={(e) => setFSummary(e.target.value)}
                  placeholder="Direct summary of the rule or workflow"
                  className="mt-1 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-spr-text-secondary">
                  Action Steps (one step per line)
                </label>
                <textarea
                  rows={4}
                  value={fStepsText}
                  onChange={(e) => setFStepsText(e.target.value)}
                  placeholder={"Open Material & GRN\nSelect the project\nSubmit with challan photo"}
                  className="mt-1 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                />
              </div>

              <div className="grid grid-cols-1 items-end gap-3 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-semibold text-spr-text-secondary">
                    Module
                  </label>
                  <select
                    value={fModule}
                    onChange={(e) => setFModule(e.target.value as FaqModule)}
                    className="mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  >
                    {(Object.keys(MODULE_LABELS) as FaqModule[]).map((mod) => (
                      <option key={mod} value={mod}>
                        {MODULE_LABELS[mod]}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-spr-text-secondary">
                    Sort Order
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={10000}
                    value={fSortOrder}
                    onChange={(e) => setFSortOrder(e.target.value)}
                    onWheel={(e) => e.currentTarget.blur()}
                    className="no-spinner mt-1 h-10 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-spr-text-secondary">
                  Visible to Roles *
                </label>
                <div className="mt-1.5 flex flex-wrap gap-2">
                  {(
                    [
                      "owner",
                      "project_owner",
                      "site_engineer",
                      "accounts_sales",
                    ] as UserRole[]
                  ).map(
                    (role) => (
                      <label
                        key={role}
                        className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-spr-border bg-spr-page px-3 py-1.5 text-xs font-medium text-spr-text-primary"
                      >
                        <input
                          type="checkbox"
                          checked={fRoles.includes(role)}
                          onChange={() => toggleRole(role)}
                        />
                        <span>{ROLE_LABELS[role]}</span>
                      </label>
                    )
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-spr-text-secondary">
                    Direct Page Link
                  </label>
                  <select
                    value={fActionRoute}
                    onChange={(e) => setFActionRoute(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                  >
                    {ACTION_ROUTE_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-spr-text-secondary">
                    Button Label
                  </label>
                  <input
                    type="text"
                    value={fActionLabel}
                    onChange={(e) => setFActionLabel(e.target.value)}
                    placeholder="e.g. Go to Material & GRN"
                    disabled={!fActionRoute}
                    className="mt-1 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm disabled:opacity-50"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-spr-text-secondary">
                  Search Keywords
                </label>
                <input
                  type="text"
                  value={fKeywords}
                  onChange={(e) => setFKeywords(e.target.value)}
                  placeholder="Optional space-separated keywords"
                  className="mt-1 w-full rounded-xl border border-spr-border bg-spr-page px-3 py-2 text-sm"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="rounded-xl border border-spr-border px-4 py-2 text-sm font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-xl bg-spr-accent px-5 py-2 text-sm font-semibold text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
                >
                  {saving ? "Saving..." : "Save FAQ"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

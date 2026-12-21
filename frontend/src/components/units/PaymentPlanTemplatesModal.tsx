"use client";

import React, { useMemo, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  Plus,
  Trash2,
  X,
} from "lucide-react";
import {
  createPaymentPlanTemplate,
  deletePaymentPlanTemplate,
  fetchPaymentPlanTemplates,
} from "@/controllers/salesController";
import {
  ConstructionStageItem,
  PaymentPlanTemplateItem,
  PaymentPlanType,
} from "@/models/models";
import { ApiError } from "@/utils/api";
import { ManageMasterLink } from "@/components/ui/ManageMasterLink";
import { TermTooltip } from "@/components/ui/TermTooltip";

const FALLBACK_STAGE_OPTIONS = [
  "Excavation",
  "Foundation / Footing",
  "Plinth Beam",
  "Column & Beam Casting",
  "Slab Casting",
  "Brickwork",
  "Plastering",
  "Concealed Electrical & Plumbing",
  "Flooring / Tiling",
  "Door / Window Frames",
  "Putty & Primer",
  "Terrace Waterproofing",
  "Lift Installation",
  "Exterior Paint",
  "Handover",
];

interface DraftRow {
  label: string;
  percentage: string;
  construction_stage_name: string;
  days_from_booking: string;
}

export function PaymentPlanTemplatesModal({
  templates,
  activeStages = [],
  isOwner = false,
  onTemplatesChange,
  onClose,
}: {
  templates: PaymentPlanTemplateItem[];
  activeStages?: ConstructionStageItem[];
  isOwner?: boolean;
  onTemplatesChange: (next: PaymentPlanTemplateItem[]) => void;
  onClose: () => void;
}) {
  const stageOptions = useMemo(() => {
    const activeNames = activeStages
      .filter((s) => s.is_active)
      .sort((a, b) => a.sequence_order - b.sequence_order || a.id - b.id)
      .map((s) => s.name);
    return activeNames.length > 0 ? activeNames : FALLBACK_STAGE_OPTIONS;
  }, [activeStages]);
  const [name, setName] = useState("");
  const [planType, setPlanType] = useState<PaymentPlanType>("clp");
  const [description, setDescription] = useState("");
  const [rows, setRows] = useState<DraftRow[]>([
    {
      label: "At Booking / Allotment",
      percentage: "20",
      construction_stage_name: "",
      days_from_booking: "0",
    },
    {
      label: "On Floor Slab Casting",
      percentage: "50",
      construction_stage_name: "Slab Casting",
      days_from_booking: "45",
    },
    {
      label: "At Possession / Handover",
      percentage: "30",
      construction_stage_name: "Handover",
      days_from_booking: "90",
    },
  ]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const totalPct = useMemo(
    () =>
      Math.round(
        rows.reduce((sum, r) => sum + (Number(r.percentage) || 0), 0) * 100
      ) / 100,
    [rows]
  );

  const addRow = () => {
    setRows((prev) => [
      ...prev,
      {
        label: "",
        percentage: "10",
        construction_stage_name: "Brickwork",
        days_from_booking: "60",
      },
    ]);
  };

  const removeRow = (idx: number) => {
    setRows((prev) => prev.filter((_, i) => i !== idx));
  };

  const updateRow = (idx: number, patch: Partial<DraftRow>) => {
    setRows((prev) =>
      prev.map((row, i) => (i === idx ? { ...row, ...patch } : row))
    );
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await createPaymentPlanTemplate({
        name,
        plan_type: planType,
        description: description || null,
        milestones: rows.map((r) => ({
          label: r.label,
          percentage: Number(r.percentage),
          construction_stage_name:
            planType === "clp" && r.construction_stage_name
              ? r.construction_stage_name
              : null,
          days_from_booking:
            r.days_from_booking !== "" ? Number(r.days_from_booking) : null,
        })),
      });
      onTemplatesChange(await fetchPaymentPlanTemplates());
      setName("");
      setDescription("");
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to save payment plan template."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (templateId: number) => {
    setError(null);
    try {
      await deletePaymentPlanTemplate(templateId);
      onTemplatesChange(await fetchPaymentPlanTemplates());
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to remove payment plan template."
      );
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="payment-plan-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/60 p-4"
    >
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-spr-border bg-spr-surface p-6 shadow-xl">
        <div className="flex items-center justify-between border-b border-spr-border pb-3">
          <div>
            <h2
              id="payment-plan-modal-title"
              className="text-lg font-bold text-spr-text-primary"
            >
              <TermTooltip
                term="clp"
                label="Payment Plans (Work-Wise &amp; Date-Wise)"
                align="left"
              />
            </h2>
            <p className="text-xs text-spr-text-secondary">
              Reusable 100% installment plans linked to site work stages or
              days from booking
            </p>
          </div>
          <button
            type="button"
            aria-label="Close modal"
            onClick={onClose}
            className="rounded-lg p-1 text-spr-text-muted hover:bg-spr-subtle"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {error && (
          <div className="mt-3 flex items-start gap-2 rounded-xl border border-spr-error/40 bg-spr-error/10 p-3 text-xs text-spr-error">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Existing Templates */}
        <div className="mt-4 space-y-2.5">
          {templates.map((tpl) => (
            <div
              key={tpl.id}
              className="rounded-xl border border-spr-border bg-spr-page p-3"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-semibold text-spr-text-primary">
                      {tpl.name}
                    </span>
                    <span className="rounded-full bg-spr-subtle px-2 py-0.5 text-[11px] font-medium">
                      {tpl.plan_type === "clp" ? "CLP" : "Time-Linked"}
                    </span>
                    {tpl.is_default && (
                      <span className="rounded-full bg-spr-accent/15 px-2 py-0.5 text-[11px] font-medium text-spr-accent">
                        Default
                      </span>
                    )}
                  </div>
                  {tpl.description && (
                    <p className="mt-0.5 text-xs text-spr-text-secondary">
                      {tpl.description}
                    </p>
                  )}
                </div>
                {!tpl.is_default && (
                  <button
                    type="button"
                    onClick={() => handleDelete(tpl.id)}
                    className="rounded-lg border border-spr-error/30 p-1.5 text-spr-error hover:bg-spr-error/10"
                    title="Delete template"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {tpl.milestones.map((ms) => (
                  <span
                    key={ms.id}
                    className="rounded-lg border border-spr-border bg-spr-surface px-2 py-0.5 text-[11px] text-spr-text-secondary"
                  >
                    {ms.label} ({ms.percentage}%)
                    {ms.construction_stage_name
                      ? ` → ${ms.construction_stage_name}`
                      : ms.days_from_booking !== null
                        ? ` · Day ${ms.days_from_booking}`
                        : ""}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>

        {/* Create New Custom Template */}
        <form
          onSubmit={handleCreate}
          className="mt-5 space-y-3 rounded-xl border border-spr-border bg-spr-page p-4"
        >
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-spr-text-primary">
              Create Custom Payment Plan
            </h3>
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                Math.abs(totalPct - 100) <= 0.01
                  ? "bg-spr-success/15 text-spr-success"
                  : "bg-spr-warning/15 text-spr-warning"
              }`}
            >
              <CheckCircle2 className="h-3.5 w-3.5" />
              Total: {totalPct}% / 100%
            </span>
          </div>

          <div className="grid gap-2 sm:grid-cols-2">
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Plan Name (e.g. Subvention 20:80 Plan)"
              className="rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs"
            />
            <select
              value={planType}
              onChange={(e) =>
                setPlanType(e.target.value as PaymentPlanType)
              }
              className="rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs"
            >
              <option value="clp">Construction-Linked (CLP)</option>
              <option value="time_linked">Time-Linked Schedule</option>
            </select>
          </div>
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Plan description (optional)"
            className="w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs"
          />

          <div className="space-y-2">
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11px] font-semibold text-spr-text-secondary">
                Installment Schedule (Total 100%)
              </span>
              {planType === "clp" && (
                <ManageMasterLink
                  tab="stages"
                  isOwner={isOwner}
                  label="Edit work stages"
                />
              )}
            </div>
            {rows.map((row, idx) => (
              <div
                key={idx}
                className="grid grid-cols-1 items-center gap-2 sm:grid-cols-[1.5fr_76px_1.2fr_auto]"
              >
                <input
                  type="text"
                  required
                  value={row.label}
                  onChange={(e) => updateRow(idx, { label: e.target.value })}
                  placeholder="Installment Label"
                  className="h-9 w-full rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs"
                />
                <input
                  type="number"
                  min={0.1}
                  max={100}
                  step="0.1"
                  required
                  value={row.percentage}
                  onChange={(e) =>
                    updateRow(idx, { percentage: e.target.value })
                  }
                  onWheel={(e) => e.currentTarget.blur()}
                  placeholder="%"
                  className="no-spinner h-9 w-full rounded-lg border border-spr-border bg-spr-surface px-2 py-1.5 text-right font-mono text-xs"
                />
                {planType === "clp" ? (
                  <select
                    value={row.construction_stage_name}
                    onChange={(e) =>
                      updateRow(idx, {
                        construction_stage_name: e.target.value,
                      })
                    }
                    className="h-9 w-full rounded-lg border border-spr-border bg-spr-surface px-2 py-1.5 text-xs"
                  >
                    <option value="">At Booking (Day 0)</option>
                    {stageOptions.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="number"
                    min={0}
                    max={1825}
                    value={row.days_from_booking}
                    onChange={(e) =>
                      updateRow(idx, { days_from_booking: e.target.value })
                    }
                    onWheel={(e) => e.currentTarget.blur()}
                    placeholder="Days offset"
                    className="no-spinner h-9 w-full rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs"
                  />
                )}
                <button
                  type="button"
                  disabled={rows.length <= 1}
                  onClick={() => removeRow(idx)}
                  className="rounded-lg border border-spr-border px-2 text-spr-text-muted hover:text-spr-error disabled:opacity-40"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <button
              type="button"
              onClick={addRow}
              className="inline-flex items-center gap-1 rounded-xl border border-spr-border bg-spr-surface px-3 py-1.5 text-xs font-medium hover:bg-spr-subtle"
            >
              <Plus className="h-3.5 w-3.5" />
              Add Installment
            </button>
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-4 py-2 text-xs font-semibold text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
            >
              {saving && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Save Plan Template
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

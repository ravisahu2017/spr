"use client";

import React, { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  Calendar,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Layers,
  Loader2,
  Send,
  ShieldCheck,
} from "lucide-react";
import {
  SendNotificationModal,
  SendNotificationPreset,
} from "@/components/notifications/SendNotificationModal";
import { optionsByCategory } from "@/controllers/masterController";
import {
  assignUnitPaymentSchedule,
  createUnitCostSheet,
  downloadCostSheetPdf,
  fetchUnitSalesDetail,
} from "@/controllers/salesController";
import {
  MasterOption,
  PaymentPlanTemplateItem,
  UnitItem,
  UnitSalesDetail,
} from "@/models/models";
import { ApiError } from "@/utils/api";
import {
  sanitizeIndianMobileInput,
  validateOptionalIndianMobile,
} from "@/utils/validators";
import { ManageMasterLink } from "@/components/ui/ManageMasterLink";
import { TermTooltip } from "@/components/ui/TermTooltip";

function formatInr(amount: number): string {
  return `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}

const FALLBACK_GST_PRESETS = [
  { label: "5% Flat", value: "5" },
  { label: "12% Shop", value: "12" },
  { label: "0% Ready/OC", value: "0" },
];

export function UnitCostSheetModalPanel({
  unit,
  templates,
  masterOptions = [],
  isOwner = false,
}: {
  unit: UnitItem;
  templates: PaymentPlanTemplateItem[];
  masterOptions?: MasterOption[];
  isOwner?: boolean;
}) {
  const dbGstSlabs = optionsByCategory(masterOptions, "gst_slab");
  const gstPresets =
    dbGstSlabs.length > 0
      ? dbGstSlabs.map((o) => ({ label: o.label, value: o.code }))
      : FALLBACK_GST_PRESETS;
  const [salesDetail, setSalesDetail] = useState<UnitSalesDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [savingSheet, setSavingSheet] = useState(false);
  const [assigningPlan, setAssigningPlan] = useState(false);
  const [downloadingId, setDownloadingId] = useState<number | null>(null);
  const [notifyPreset, setNotifyPreset] =
    useState<SendNotificationPreset | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Calculator form states
  const [prospectName, setProspectName] = useState(
    unit.buyer_name_ref ?? unit.hold_prospect_name ?? ""
  );
  const [prospectPhone, setProspectPhone] = useState(
    unit.hold_prospect_phone ?? ""
  );
  const [negotiatedRate, setNegotiatedRate] = useState(
    String(unit.rate_per_sqft)
  );
  const [discountAmount, setDiscountAmount] = useState("0");
  const [plcAmount, setPlcAmount] = useState(String(unit.plc_amount));
  const [parkingCharges, setParkingCharges] = useState(
    String(unit.parking_charges)
  );
  const [maintenanceDeposit, setMaintenanceDeposit] = useState(
    unit.unit_type === "shop" ? "35000" : "50000"
  );
  const [gstPercentage, setGstPercentage] = useState(
    unit.unit_type === "shop" ? "12" : "5"
  );
  const [validUntil, setValidUntil] = useState("");
  const [notes, setNotes] = useState("");

  // Payment plan assignment state
  const [selectedCostSheetId, setSelectedCostSheetId] = useState("");
  const [selectedTemplateId, setSelectedTemplateId] = useState(() =>
    String(templates.find((t) => t.is_default)?.id ?? templates[0]?.id ?? "")
  );
  const [bookingDate, setBookingDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const detail = await fetchUnitSalesDetail(unit.id);
        if (!active) return;
        setSalesDetail(detail);
        if (detail.cost_sheets.length > 0) {
          setSelectedCostSheetId(String(detail.cost_sheets[0].id));
        }
      } catch (err) {
        if (!active) return;
        setError(
          err instanceof ApiError
            ? err.message
            : "Failed to load unit cost sheets."
        );
      } finally {
        if (active) setLoading(false);
      }
    };
    void load();
    return () => {
      active = false;
    };
  }, [unit.id]);

  const preview = useMemo(() => {
    const rate = Number(negotiatedRate) || unit.rate_per_sqft;
    const discount = Number(discountAmount) || 0;
    const plc = Number(plcAmount) || 0;
    const parking = Number(parkingCharges) || 0;
    const maint = Number(maintenanceDeposit) || 0;
    const gstPct = Number(gstPercentage) || 0;

    const basePrice = Math.round(unit.super_built_up_area_sqft * rate * 100) / 100;
    const taxable = Math.round(Math.max(0, basePrice - discount + plc + parking) * 100) / 100;
    const gstAmt = Math.round(taxable * (gstPct / 100) * 100) / 100;
    const totalPayable = Math.round((taxable + gstAmt + maint) * 100) / 100;
    return { basePrice, taxable, gstAmt, totalPayable };
  }, [
    unit.super_built_up_area_sqft,
    unit.rate_per_sqft,
    negotiatedRate,
    discountAmount,
    plcAmount,
    parkingCharges,
    maintenanceDeposit,
    gstPercentage,
  ]);

  const handleSaveCostSheet = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmedName = prospectName.trim();
    if (trimmedName && trimmedName.length < 2) {
      setError("Prospect / Buyer Name must be at least 2 characters.");
      return;
    }
    const phoneCheck = validateOptionalIndianMobile(
      prospectPhone,
      "Phone Number"
    );
    if (phoneCheck.error) {
      setError(phoneCheck.error);
      return;
    }
    setSavingSheet(true);
    setError(null);
    try {
      const rateNum = Number(negotiatedRate);
      const created = await createUnitCostSheet(unit.id, {
        prospect_name: trimmedName || null,
        prospect_phone: phoneCheck.value,
        negotiated_rate_per_sqft:
          rateNum > 0 && rateNum !== unit.rate_per_sqft ? rateNum : null,
        discount_amount: Number(discountAmount) || 0,
        plc_amount: Number(plcAmount) || 0,
        parking_charges: Number(parkingCharges) || 0,
        maintenance_deposit: Number(maintenanceDeposit) || 0,
        gst_percentage: Number(gstPercentage) || 0,
        valid_until: validUntil || null,
        notes: notes || null,
      });
      const updated = await fetchUnitSalesDetail(unit.id);
      setSalesDetail(updated);
      setSelectedCostSheetId(String(created.id));
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to save Cost Sheet."
      );
    } finally {
      setSavingSheet(false);
    }
  };

  const handleDownloadPdf = async (costSheetId: number, quoteNumber: string) => {
    setDownloadingId(costSheetId);
    setError(null);
    try {
      await downloadCostSheetPdf(costSheetId, quoteNumber);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to export PDF."
      );
    } finally {
      setDownloadingId(null);
    }
  };

  const handleAssignSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCostSheetId || !selectedTemplateId) return;
    setAssigningPlan(true);
    setError(null);
    try {
      await assignUnitPaymentSchedule(unit.id, {
        template_id: Number(selectedTemplateId),
        cost_sheet_id: Number(selectedCostSheetId),
        booking_date: bookingDate || null,
      });
      const updated = await fetchUnitSalesDetail(unit.id);
      setSalesDetail(updated);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to assign Payment Schedule."
      );
    } finally {
      setAssigningPlan(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center gap-2 py-6 text-sm text-spr-text-muted">
        <Loader2 className="h-4 w-4 animate-spin" />
        <span>Loading Cost Sheets & Payment Schedule...</span>
      </div>
    );
  }

  return (
    <div className="mt-4 space-y-5">
      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-spr-error/40 bg-spr-error/10 p-3 text-xs text-spr-error">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Interactive Calculator Form */}
      <form
        onSubmit={handleSaveCostSheet}
        className="space-y-3 rounded-xl border border-spr-border bg-spr-page p-4"
      >
        <div className="flex items-center justify-between">
          <h3 className="flex items-center gap-1.5 text-sm font-bold text-spr-text-primary">
            <FileSpreadsheet className="h-4 w-4 text-spr-accent" />
            <span>Flat Price Sheet Calculator</span>
          </h3>
          <span className="text-[11px] font-medium text-spr-text-muted">
            <TermTooltip
              term="sba"
              label={`Total Area: ${unit.super_built_up_area_sqft} sq.ft`}
              align="right"
            />
          </span>
        </div>

        <div className="grid grid-cols-1 items-end gap-2.5 sm:grid-cols-2">
          <input
            type="text"
            value={prospectName}
            onChange={(e) => setProspectName(e.target.value)}
            placeholder="Prospect / Buyer Name"
            className="h-9 w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-1.5 text-xs"
          />
          <input
            type="tel"
            inputMode="numeric"
            maxLength={14}
            value={prospectPhone}
            onChange={(e) =>
              setProspectPhone(sanitizeIndianMobileInput(e.target.value))
            }
            placeholder="10-digit Phone Number"
            className="h-9 w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-1.5 text-xs"
          />
        </div>

        <div className="grid grid-cols-1 items-end gap-2.5 sm:grid-cols-3">
          <div>
            <label className="block text-[11px] font-medium text-spr-text-secondary">
              Rate / sq.ft (₹)
            </label>
            <input
              type="number"
              min={1}
              step="0.01"
              required
              value={negotiatedRate}
              onChange={(e) => setNegotiatedRate(e.target.value)}
              onWheel={(e) => e.currentTarget.blur()}
              className="no-spinner mt-1 h-9 w-full rounded-xl border border-spr-border bg-spr-surface px-2.5 py-1.5 font-mono text-xs"
            />
          </div>
          <div>
            <label className="block text-[11px] font-medium text-spr-text-secondary">
              Discount (₹)
            </label>
            <input
              type="number"
              min={0}
              step="0.01"
              value={discountAmount}
              onChange={(e) => setDiscountAmount(e.target.value)}
              onWheel={(e) => e.currentTarget.blur()}
              className="no-spinner mt-1 h-9 w-full rounded-xl border border-spr-border bg-spr-surface px-2.5 py-1.5 font-mono text-xs"
            />
          </div>
          <div>
            <label className="block text-[11px] font-medium text-spr-text-secondary">
              <TermTooltip term="plc" label="Location Charge (PLC ₹)" align="right" />
            </label>
            <input
              type="number"
              min={0}
              step="0.01"
              value={plcAmount}
              onChange={(e) => setPlcAmount(e.target.value)}
              onWheel={(e) => e.currentTarget.blur()}
              className="no-spinner mt-1 h-9 w-full rounded-xl border border-spr-border bg-spr-surface px-2.5 py-1.5 font-mono text-xs"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 items-end gap-2.5 sm:grid-cols-3">
          <div>
            <label className="block text-[11px] font-medium text-spr-text-secondary">
              Parking (₹)
            </label>
            <input
              type="number"
              min={0}
              step="0.01"
              value={parkingCharges}
              onChange={(e) => setParkingCharges(e.target.value)}
              onWheel={(e) => e.currentTarget.blur()}
              className="no-spinner mt-1 h-9 w-full rounded-xl border border-spr-border bg-spr-surface px-2.5 py-1.5 font-mono text-xs"
            />
          </div>
          <div>
            <label className="block text-[11px] font-medium text-spr-text-secondary">
              Maintenance Dep. (₹)
            </label>
            <input
              type="number"
              min={0}
              step="0.01"
              value={maintenanceDeposit}
              onChange={(e) => setMaintenanceDeposit(e.target.value)}
              onWheel={(e) => e.currentTarget.blur()}
              className="no-spinner mt-1 h-9 w-full rounded-xl border border-spr-border bg-spr-surface px-2.5 py-1.5 font-mono text-xs"
            />
          </div>
          <div>
            <label className="block text-[11px] font-medium text-spr-text-secondary">
              <TermTooltip term="gst" label="GST (%)" align="right" />
            </label>
            <input
              type="number"
              min={0}
              max={28}
              step="0.1"
              value={gstPercentage}
              onChange={(e) => setGstPercentage(e.target.value)}
              onWheel={(e) => e.currentTarget.blur()}
              className="no-spinner mt-1 h-9 w-full rounded-xl border border-spr-border bg-spr-surface px-2.5 py-1.5 font-mono text-xs"
            />
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
          <span className="text-spr-text-muted">GST Presets:</span>
          {gstPresets.map((preset) => (
            <button
              key={preset.value}
              type="button"
              onClick={() => setGstPercentage(preset.value)}
              className={`rounded-lg border px-2 py-0.5 font-medium ${
                gstPercentage === preset.value
                  ? "border-spr-accent bg-spr-accent/10 text-spr-accent"
                  : "border-spr-border bg-spr-surface text-spr-text-secondary"
              }`}
            >
              {preset.label}
            </button>
          ))}
          <ManageMasterLink
            tab="gst_slab"
            isOwner={isOwner}
            label="Edit GST rates"
            className="ml-auto"
          />
        </div>

        <div className="grid grid-cols-1 items-end gap-2.5 sm:grid-cols-2">
          <div>
            <label className="block text-[11px] font-medium text-spr-text-secondary">
              Quote Valid Until
            </label>
            <input
              type="date"
              value={validUntil}
              onChange={(e) => setValidUntil(e.target.value)}
              title="Quote valid until"
              className="mt-1 h-9 w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-1.5 text-xs"
            />
          </div>
          <div>
            <label className="block text-[11px] font-medium text-spr-text-secondary">
              Special Quote Remarks
            </label>
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Special quote remarks"
              className="mt-1 h-9 w-full rounded-xl border border-spr-border bg-spr-surface px-3 py-1.5 text-xs"
            />
          </div>
        </div>

        {/* Live Pricing Preview */}
        <div className="space-y-1 rounded-xl border border-spr-border bg-spr-surface p-3 text-xs">
          <div className="flex justify-between text-spr-text-secondary">
            <span>Base Price</span>
            <span className="font-mono">{formatInr(preview.basePrice)}</span>
          </div>
          <div className="flex justify-between text-spr-text-secondary">
            <span>Taxable Subtotal</span>
            <span className="font-mono">{formatInr(preview.taxable)}</span>
          </div>
          <div className="flex justify-between text-spr-text-secondary">
            <span>GST ({gstPercentage || 0}%)</span>
            <span className="font-mono">{formatInr(preview.gstAmt)}</span>
          </div>
          <div className="flex justify-between border-t border-spr-border pt-1.5 font-bold text-spr-text-primary">
            <span>Estimated Total Payable</span>
            <span className="font-mono text-sm text-spr-accent">
              {formatInr(preview.totalPayable)}
            </span>
          </div>
        </div>

        <button
          type="submit"
          disabled={savingSheet}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2 text-xs font-semibold text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
        >
          {savingSheet && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
          <span>Save Price Sheet</span>
        </button>
      </form>

      {/* Saved Quotes List with 1-Click PDF Export */}
      <div className="space-y-2">
        <h4 className="text-xs font-bold uppercase tracking-wider text-spr-text-muted">
          Saved Price Sheets ({salesDetail?.cost_sheets.length ?? 0})
        </h4>
        {!salesDetail || salesDetail.cost_sheets.length === 0 ? (
          <p className="rounded-xl border border-dashed border-spr-border p-3 text-xs text-spr-text-secondary">
            Save a Price Sheet above to download a PDF quote or set a payment
            schedule.
          </p>
        ) : (
          <div className="space-y-2">
            {salesDetail.cost_sheets.map((cs) => (
              <div
                key={cs.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-spr-border bg-spr-page p-3 text-xs"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono font-bold text-spr-accent">
                      {cs.quote_number}
                    </span>
                    <span className="font-semibold text-spr-text-primary">
                      {formatInr(cs.total_payable)}
                    </span>
                  </div>
                  <p className="mt-0.5 text-[11px] text-spr-text-secondary">
                    {cs.prospect_name || "General Quote"} · Rate ₹
                    {cs.effective_rate_per_sqft}/sq.ft · GST {cs.gst_percentage}
                    %
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    disabled={downloadingId === cs.id}
                    onClick={() => handleDownloadPdf(cs.id, cs.quote_number)}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-spr-inverse px-3 py-1.5 text-xs font-semibold text-spr-text-inverse hover:opacity-90 disabled:opacity-60"
                  >
                    {downloadingId === cs.id ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <Download className="h-3.5 w-3.5" />
                    )}
                    <span>Download Price Sheet PDF</span>
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      setNotifyPreset({
                        title: `Share Cost Sheet ${cs.quote_number}`,
                        eventKey: "cost_sheet_shared",
                        projectId: cs.project_id,
                        defaultMode: "spr_whatsapp_with_sms_fallback",
                        recipientName:
                          cs.prospect_name ??
                          unit.buyer_name_ref ??
                          unit.hold_prospect_name ??
                          "Prospect",
                        recipientPhone:
                          cs.prospect_phone ?? unit.hold_prospect_phone ?? "",
                        recipientRole: "buyer",
                        referenceType: "cost_sheet",
                        referenceId: cs.id,
                        initialMessage: `SPR Infra Homes Quote ${cs.quote_number} (${cs.project_name} - Unit ${cs.unit_number}): Total Payable ${formatInr(cs.total_payable)} (incl. GST & charges).${cs.valid_until ? ` Valid until ${cs.valid_until}.` : ""}`,
                      })
                    }
                    className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-subtle px-3 py-1.5 text-xs font-semibold text-spr-text-primary hover:bg-spr-elevated"
                  >
                    <Send className="h-3.5 w-3.5 text-spr-accent" />
                    <span>Share / Notify</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Assign Payment Plan Schedule */}
      {salesDetail && salesDetail.cost_sheets.length > 0 && (
        <div className="space-y-3 rounded-xl border border-spr-border bg-spr-page p-4">
          <h3 className="flex items-center gap-1.5 text-sm font-bold text-spr-text-primary">
            <Layers className="h-4 w-4 text-spr-accent" />
            <TermTooltip
              term="clp"
              label="Payment Schedule (CLP / Time-Linked)"
              align="left"
            />
          </h3>

          <form
            onSubmit={handleAssignSchedule}
            className="grid gap-2 sm:grid-cols-[1fr_1fr_auto]"
          >
            <select
              value={selectedCostSheetId}
              onChange={(e) => setSelectedCostSheetId(e.target.value)}
              className="rounded-xl border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs"
            >
              {salesDetail.cost_sheets.map((cs) => (
                <option key={cs.id} value={String(cs.id)}>
                  {cs.quote_number} ({formatInr(cs.total_payable)})
                </option>
              ))}
            </select>
            <select
              value={selectedTemplateId}
              onChange={(e) => setSelectedTemplateId(e.target.value)}
              className="rounded-xl border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs"
            >
              {templates.map((tpl) => (
                <option key={tpl.id} value={String(tpl.id)}>
                  {tpl.name} ({tpl.plan_type === "clp" ? "CLP" : "Time"})
                </option>
              ))}
            </select>
            <input
              type="date"
              value={bookingDate}
              onChange={(e) => setBookingDate(e.target.value)}
              className="rounded-xl border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs"
            />
            <button
              type="submit"
              disabled={assigningPlan || !selectedTemplateId}
              className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-spr-accent px-3.5 py-2 text-xs font-semibold text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60 sm:col-span-3"
            >
              {assigningPlan && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              <span>Generate & Link Payment Schedule</span>
            </button>
          </form>

          {salesDetail.active_schedule.length > 0 && (
            <div className="space-y-1.5">
              <p className="text-[11px] font-semibold text-spr-text-secondary">
                Active Plan: {salesDetail.active_schedule[0].template_name}
              </p>
              <div className="max-h-56 space-y-1.5 overflow-y-auto pr-1">
                {salesDetail.active_schedule.map((item) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between gap-2 rounded-lg border border-spr-border bg-spr-surface p-2 text-xs"
                  >
                    <div>
                      <p className="font-medium text-spr-text-primary">
                        {item.sequence_order}. {item.label} ({item.percentage}%)
                      </p>
                      <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-spr-text-muted">
                        {item.linked_milestone_label ? (
                          <span className="inline-flex items-center gap-1">
                            {item.linked_milestone_is_verified ? (
                              <ShieldCheck className="h-3 w-3 text-spr-success" />
                            ) : (
                              <CheckCircle2 className="h-3 w-3 text-spr-warning" />
                            )}
                            {item.linked_milestone_label} ·{" "}
                            {item.linked_milestone_completion_percentage ?? 0}%
                            {item.linked_milestone_is_verified
                              ? " (Verified)"
                              : ""}
                          </span>
                        ) : item.target_due_date ? (
                          <span className="inline-flex items-center gap-1">
                            <Calendar className="h-3 w-3" />
                            Due {item.target_due_date}
                          </span>
                        ) : (
                          <span>{item.construction_stage_name ?? "Booking"}</span>
                        )}
                      </div>
                    </div>
                    <span className="font-mono font-semibold text-spr-text-primary">
                      {formatInr(item.amount_due)}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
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

"use client";

import React, { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  ExternalLink,
  Info,
  Loader2,
  MessageSquare,
  Send,
  Smartphone,
  Users,
  X,
} from "lucide-react";
import {
  CHANNEL_MODE_META,
  dispatchNotification,
  fetchInternalRecipients,
  INTERNAL_ROLE_LABELS,
} from "@/controllers/notificationController";
import {
  InternalRecipientGroup,
  NotificationChannelMode,
  NotificationDispatchResponse,
  ProjectSummary,
  UserRole,
} from "@/models/models";
import { ApiError } from "@/utils/api";
import {
  sanitizeIndianMobileInput,
  validateIndianMobile,
  validateRequiredText,
} from "@/utils/validators";

const INTERNAL_ROLE_ORDER: UserRole[] = [
  "owner",
  "accounts_sales",
  "project_owner",
  "site_engineer",
];

const CUSTOMER_EVENT_KEYS = new Set([
  "customer_sales_update",
  "cost_sheet_shared",
  "unit_token_hold",
  "hold_expiring_soon",
  "unit_booked_sold",
  "demand_letter_issued",
  "demand_payment_overdue",
  "payment_receipt_issued",
  "legal_doc_shared",
]);

const CUSTOMER_ROLE_VALUES = new Set(["buyer", "customer", "prospect"]);

function isCustomerPreset(
  preset: SendNotificationPreset,
  isInternal: boolean
): boolean {
  if (isInternal) return false;
  if (preset.allowAudienceSwitch) return true;
  if (CUSTOMER_EVENT_KEYS.has(preset.eventKey)) return true;
  return CUSTOMER_ROLE_VALUES.has((preset.recipientRole ?? "").toLowerCase());
}

const MODE_OPTIONS: Array<{
  mode: NotificationChannelMode;
  icon: React.ComponentType<{ className?: string }>;
}> = [
  { mode: "spr_whatsapp_with_sms_fallback", icon: Send },
  { mode: "user_whatsapp", icon: MessageSquare },
  { mode: "sms", icon: Smartphone },
];

export interface SendNotificationPreset {
  title: string;
  eventKey: string;
  projectId?: number | null;
  defaultMode?: NotificationChannelMode;
  isInternal?: boolean;
  allowAudienceSwitch?: boolean;
  defaultTargetRole?: UserRole | null;
  recipientName: string;
  recipientPhone: string;
  recipientRole?: string | null;
  initialMessage: string;
  referenceType?: string | null;
  referenceId?: number | null;
}

export function SendNotificationModal({
  preset,
  projects = [],
  onClose,
  onDispatched,
}: {
  preset: SendNotificationPreset;
  projects?: ProjectSummary[];
  onClose: () => void;
  onDispatched?: (res: NotificationDispatchResponse) => void;
}) {
  const [isInternal, setIsInternal] = useState<boolean>(
    Boolean(preset.isInternal)
  );
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(
    preset.projectId ?? projects[0]?.id ?? null
  );
  const [targetRole, setTargetRole] = useState<UserRole>(
    preset.defaultTargetRole ?? "project_owner"
  );
  const [recipientGroups, setRecipientGroups] = useState<
    InternalRecipientGroup[]
  >([]);
  const [loadingRecipients, setLoadingRecipients] = useState(false);
  const [selectedMemberId, setSelectedMemberId] = useState<number | null>(null);
  const [recipientName, setRecipientName] = useState(preset.recipientName);
  const [recipientPhone, setRecipientPhone] = useState(preset.recipientPhone);
  const [channelMode, setChannelMode] = useState<NotificationChannelMode>(() => {
    const initialCustomer = isCustomerPreset(preset, Boolean(preset.isInternal));
    if (initialCustomer) {
      return preset.defaultMode && preset.defaultMode !== "user_whatsapp"
        ? preset.defaultMode
        : "spr_whatsapp_with_sms_fallback";
    }
    return preset.defaultMode ?? "user_whatsapp";
  });
  const [messageText, setMessageText] = useState(preset.initialMessage);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<NotificationDispatchResponse | null>(
    null
  );

  const applyRoleSelection = (
    groups: InternalRecipientGroup[],
    nextRole: UserRole,
    explicitUserId?: number | null
  ) => {
    const group = groups.find((g) => g.role === nextRole);
    const candidates = group?.candidates ?? [];
    if (candidates.length === 0) {
      setSelectedMemberId(null);
      setRecipientName(INTERNAL_ROLE_LABELS[nextRole]);
      setRecipientPhone("");
      return;
    }
    const chosen =
      (explicitUserId != null
        ? candidates.find((c) => c.user_id === explicitUserId)
        : undefined) ?? candidates[0];
    setSelectedMemberId(chosen.user_id);
    setRecipientName(chosen.full_name);
    setRecipientPhone(chosen.phone);
  };

  useEffect(() => {
    if (!isInternal) {
      return;
    }
    let cancelled = false;
    void Promise.resolve().then(() => {
      if (!cancelled) setLoadingRecipients(true);
    });
    fetchInternalRecipients(selectedProjectId)
      .then((groups) => {
        if (cancelled) return;
        setRecipientGroups(groups);
        applyRoleSelection(groups, targetRole);
      })
      .catch(() => {
        if (!cancelled) setRecipientGroups([]);
      })
      .finally(() => {
        if (!cancelled) setLoadingRecipients(false);
      });
    return () => {
      cancelled = true;
    };
    // Intentionally re-fetch only when toggling internal mode or switching project
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isInternal, selectedProjectId]);

  const activeGroup = recipientGroups.find((g) => g.role === targetRole);
  const activeCandidates = activeGroup?.candidates ?? [];

  const isCustomerSend = isCustomerPreset(preset, isInternal);
  const effectiveEventKey = preset.allowAudienceSwitch
    ? isInternal
      ? "internal_team_notice"
      : "customer_sales_update"
    : preset.eventKey;
  const effectiveRecipientRole = isInternal
    ? targetRole
    : preset.allowAudienceSwitch
      ? "buyer"
      : (preset.recipientRole ?? null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const nameCheck = validateRequiredText(recipientName, "Recipient Name", 2);
    if (nameCheck.error) {
      setError(nameCheck.error);
      return;
    }
    const phoneCheck = validateIndianMobile(recipientPhone, "Mobile Number");
    if (phoneCheck.error) {
      setError(phoneCheck.error);
      return;
    }
    setSending(true);
    setError(null);
    try {
      const res = await dispatchNotification({
        event_key: effectiveEventKey,
        project_id: isInternal
          ? selectedProjectId
          : (preset.projectId ?? null),
        recipient_name: nameCheck.value,
        recipient_phone: phoneCheck.value,
        recipient_role: effectiveRecipientRole,
        target_role: isInternal ? targetRole : null,
        channel_mode: channelMode,
        custom_message: messageText.trim(),
        reference_type: preset.referenceType ?? null,
        reference_id: preset.referenceId ?? null,
      });
      setResult(res);
      onDispatched?.(res);
      if (res.whatsapp_url) {
        window.open(res.whatsapp_url, "_blank", "noopener,noreferrer");
      }
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to dispatch notification."
      );
    } finally {
      setSending(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="send-notification-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/60 p-4"
    >
      <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-spr-border bg-spr-surface p-5 shadow-xl">
        <div className="mb-4 flex items-center justify-between gap-2">
          <div>
            <h3
              id="send-notification-modal-title"
              className="text-base font-semibold text-spr-text-primary"
            >
              {preset.title}
            </h3>
            <p className="text-xs text-spr-text-secondary">
              {isCustomerSend
                ? "Messages to buyers always go from Official SPR WhatsApp (or SMS)."
                : "Choose how to send this message (Company WhatsApp, your own WhatsApp, or SMS)."}
            </p>
          </div>
          <button
            type="button"
            aria-label="Close modal"
            onClick={onClose}
            className="rounded-lg border border-spr-border bg-spr-subtle p-1 text-spr-text-secondary hover:text-spr-text-primary"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {error ? (
          <div className="mb-3 flex items-start gap-2 rounded-xl border border-spr-error/40 bg-spr-error/10 p-3 text-xs text-spr-error">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        ) : null}

        {result ? (
          <div className="mb-4 space-y-2 rounded-xl border border-spr-success/40 bg-spr-success/10 p-3.5 text-xs text-spr-text-primary">
            <div className="flex items-center gap-2 font-semibold text-spr-success">
              <CheckCircle2 className="h-4 w-4" />
              <span>
                Status: {result.log.status.replace(/_/g, " ").toUpperCase()}
              </span>
            </div>
            {result.log.fallback_used && result.log.fallback_reason ? (
              <p className="text-spr-text-secondary">
                Automatic SMS Fallback triggered: {result.log.fallback_reason}
              </p>
            ) : null}
            {result.log.error_message ? (
              <p className="text-spr-error">{result.log.error_message}</p>
            ) : null}
            {result.whatsapp_url ? (
              <a
                href={result.whatsapp_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg bg-spr-accent px-3 py-1.5 text-xs font-medium text-spr-text-inverse hover:bg-spr-accent-hover"
              >
                <ExternalLink className="h-3.5 w-3.5" />
                Open in WhatsApp
              </a>
            ) : null}
          </div>
        ) : null}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          {preset.allowAudienceSwitch ? (
            <div className="flex items-center gap-2 rounded-xl border border-spr-border bg-spr-subtle p-1">
              <button
                type="button"
                onClick={() => setIsInternal(true)}
                className={`flex-1 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  isInternal
                    ? "bg-spr-accent text-spr-text-inverse"
                    : "text-spr-text-secondary hover:text-spr-text-primary"
                }`}
              >
                Internal Team (Staff)
              </button>
              <button
                type="button"
                onClick={() => {
                  setIsInternal(false);
                  setRecipientName("");
                  setRecipientPhone("");
                  if (channelMode === "user_whatsapp") {
                    setChannelMode("spr_whatsapp_with_sms_fallback");
                  }
                }}
                className={`flex-1 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  !isInternal
                    ? "bg-spr-accent text-spr-text-inverse"
                    : "text-spr-text-secondary hover:text-spr-text-primary"
                }`}
              >
                Real Customer (Sales)
              </button>
            </div>
          ) : null}

          {isInternal ? (
            <div className="space-y-2.5 rounded-xl border border-spr-border bg-spr-subtle p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-spr-text-primary">
                  <Users className="h-3.5 w-3.5 text-spr-accent" />
                  Send To Internal Role (1 Recipient)
                </span>
                {channelMode === "user_whatsapp" ? (
                  <span className="text-[11px] text-spr-text-muted">
                    WhatsApp sends to 1 recipient at a time
                  </span>
                ) : null}
              </div>

              {projects.length > 0 ? (
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-spr-text-secondary">
                    Project Context (resolves Project Owner &amp; Engineer)
                  </label>
                  <select
                    value={selectedProjectId ?? ""}
                    onChange={(e) =>
                      setSelectedProjectId(
                        e.target.value ? Number(e.target.value) : null
                      )
                    }
                    className="w-full rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs text-spr-text-primary"
                  >
                    {projects.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name} ({p.code})
                      </option>
                    ))}
                  </select>
                </div>
              ) : null}

              <div className="grid grid-cols-2 gap-2">
                {INTERNAL_ROLE_ORDER.map((r) => {
                  const group = recipientGroups.find((g) => g.role === r);
                  const selected = targetRole === r;
                  const count = group?.candidates.length ?? 0;
                  return (
                    <button
                      key={r}
                      type="button"
                      onClick={() => {
                        setTargetRole(r);
                        applyRoleSelection(recipientGroups, r);
                      }}
                      className={`flex flex-col items-start rounded-xl border px-3 py-2 text-left transition ${
                        selected
                          ? "border-spr-accent bg-spr-accent/10"
                          : "border-spr-border bg-spr-surface hover:bg-spr-elevated"
                      }`}
                    >
                      <span className="text-xs font-semibold text-spr-text-primary">
                        {INTERNAL_ROLE_LABELS[r]}
                      </span>
                      <span className="mt-0.5 text-[10px] text-spr-text-secondary">
                        {loadingRecipients
                          ? "Loading..."
                          : group?.fallback_to_owner
                            ? "No PO assigned · Defaults to Owner"
                            : count > 0
                              ? `${count} active ${count === 1 ? "member" : "members"}`
                              : "No active user found"}
                      </span>
                    </button>
                  );
                })}
              </div>

              {activeGroup?.fallback_to_owner && activeCandidates[0] ? (
                <div className="flex items-start gap-1.5 rounded-lg border border-spr-warning/30 bg-spr-warning/10 p-2 text-[11px] text-spr-warning">
                  <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  <span>
                    No Project Owner is assigned to this project — automatically
                    defaulting to Owner ({activeCandidates[0].full_name}).
                  </span>
                </div>
              ) : null}

              {activeCandidates.length > 1 ? (
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-spr-text-secondary">
                    Choose {INTERNAL_ROLE_LABELS[targetRole]} Recipient
                  </label>
                  <select
                    value={selectedMemberId ?? activeCandidates[0].user_id}
                    onChange={(e) =>
                      applyRoleSelection(
                        recipientGroups,
                        targetRole,
                        Number(e.target.value)
                      )
                    }
                    className="w-full rounded-lg border border-spr-border bg-spr-surface px-2.5 py-1.5 text-xs text-spr-text-primary"
                  >
                    {activeCandidates.map((c) => (
                      <option key={c.user_id} value={c.user_id}>
                        {c.full_name} ({c.phone})
                      </option>
                    ))}
                  </select>
                </div>
              ) : null}
            </div>
          ) : null}

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                Recipient Name *
              </label>
              <input
                type="text"
                required
                value={recipientName}
                onChange={(e) => setRecipientName(e.target.value)}
                className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                Mobile Number *
              </label>
              <input
                type="tel"
                inputMode="numeric"
                maxLength={14}
                required
                value={recipientPhone}
                onChange={(e) =>
                  setRecipientPhone(sanitizeIndianMobileInput(e.target.value))
                }
                placeholder="10-digit mobile (e.g. 9810200101)"
                className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 font-mono text-xs text-spr-text-primary focus:outline-none"
              />
            </div>
          </div>

          <div>
            <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
              <label className="block text-xs font-medium text-spr-text-secondary">
                Delivery Channel Mode
              </label>
              {isCustomerSend ? (
                <span className="rounded-md bg-spr-info/15 px-2 py-0.5 text-[10px] font-semibold text-spr-info">
                  Official Company Channels Only
                </span>
              ) : null}
            </div>
            <div className="grid gap-2">
              {(isCustomerSend
                ? MODE_OPTIONS.filter((opt) => opt.mode !== "user_whatsapp")
                : MODE_OPTIONS
              ).map(({ mode, icon: Icon }) => {
                const selected = channelMode === mode;
                const meta = CHANNEL_MODE_META[mode];
                return (
                  <button
                    key={mode}
                    type="button"
                    onClick={() => setChannelMode(mode)}
                    className={`flex items-start gap-2.5 rounded-xl border p-2.5 text-left transition ${
                      selected
                        ? "border-spr-accent bg-spr-accent/10"
                        : "border-spr-border bg-spr-subtle hover:bg-spr-elevated"
                    }`}
                  >
                    <Icon
                      className={`mt-0.5 h-4 w-4 shrink-0 ${
                        selected ? "text-spr-accent" : "text-spr-text-secondary"
                      }`}
                    />
                    <div>
                      <p className="text-xs font-semibold text-spr-text-primary">
                        {meta.label}
                      </p>
                      <p className="text-[11px] text-spr-text-secondary">
                        {meta.description}
                      </p>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
              Message Preview / Text *
            </label>
            <textarea
              rows={4}
              required
              value={messageText}
              onChange={(e) => setMessageText(e.target.value)}
              className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary focus:outline-none"
            />
          </div>

          <div className="flex justify-end gap-2 pt-1">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-spr-border px-3.5 py-2 text-xs font-medium text-spr-text-secondary hover:bg-spr-subtle"
            >
              {result ? "Close" : "Cancel"}
            </button>
            <button
              type="submit"
              disabled={sending}
              className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-4 py-2 text-xs font-semibold text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
            >
              {sending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              {channelMode === "user_whatsapp"
                ? "Log & Open WhatsApp"
                : channelMode === "sms"
                  ? "Send SMS"
                  : "Send via SPR WhatsApp"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

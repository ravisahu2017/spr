"use client";

import React, { useMemo, useState } from "react";
import {
  AlertCircle,
  Bell,
  CheckCircle2,
  ExternalLink,
  Loader2,
  MessageSquare,
  RefreshCw,
  RotateCw,
  Search,
  Send,
  SlidersHorizontal,
  Smartphone,
} from "lucide-react";
import {
  SendNotificationModal,
  SendNotificationPreset,
} from "@/components/notifications/SendNotificationModal";
import {
  CHANNEL_MODE_META,
  fetchNotificationHubBoard,
  INTERNAL_ROLE_LABELS,
  NOTIFICATION_CATEGORY_LABELS,
  resendNotificationLog,
  updateNotificationRule,
} from "@/controllers/notificationController";
import {
  NotificationCategory,
  NotificationChannelMode,
  NotificationDeliveryStatus,
  NotificationHubBoard,
  NotificationLogItem,
  NotificationRuleItem,
  NotificationRuleUpdatePayload,
  ProjectSummary,
  UserRole,
} from "@/models/models";

const INTERNAL_ROLE_ORDER: UserRole[] = [
  "owner",
  "accounts_sales",
  "project_owner",
  "site_engineer",
];
import { ApiError } from "@/utils/api";

const STATUS_BADGE: Record<
  NotificationDeliveryStatus,
  { label: string; className: string }
> = {
  sent: { label: "Sent", className: "bg-spr-success/15 text-spr-success" },
  fallback_sms_sent: {
    label: "SMS Fallback Sent",
    className: "bg-spr-warning/15 text-spr-warning",
  },
  opened_in_user_whatsapp: {
    label: "Opened in WhatsApp",
    className: "bg-spr-info/15 text-spr-info",
  },
  failed: { label: "Failed", className: "bg-spr-error/15 text-spr-error" },
  skipped: {
    label: "Rule Disabled",
    className: "bg-spr-subtle text-spr-text-muted",
  },
};

function formatIst(iso: string): string {
  return new Date(iso).toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function NotificationsHubClient({
  initialBoard,
  projects,
  userRole,
}: {
  initialBoard: NotificationHubBoard;
  projects: ProjectSummary[];
  userRole: UserRole;
}) {
  const isOwner = userRole === "owner";
  const [board, setBoard] = useState<NotificationHubBoard>(initialBoard);
  const [activeTab, setActiveTab] = useState<"logs" | "rules">("logs");
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState<
    "all" | NotificationCategory
  >("all");
  const [modeFilter, setModeFilter] = useState<
    "all" | NotificationChannelMode
  >("all");
  const [statusFilter, setStatusFilter] = useState<
    "all" | NotificationDeliveryStatus
  >("all");
  const [projectFilter, setProjectFilter] = useState<string>("all");

  const [refreshing, setRefreshing] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [sendPreset, setSendPreset] = useState<SendNotificationPreset | null>(
    null
  );

  // Rule inline editing
  const [editingRuleId, setEditingRuleId] = useState<number | null>(null);
  const [rWaTpl, setRWaTpl] = useState("");
  const [rSmsTpl, setRSmsTpl] = useState("");
  const [rMsgTpl, setRMsgTpl] = useState("");

  const projectNameById = useMemo(() => {
    const map: Record<number, string> = {};
    for (const p of projects) map[p.id] = p.name;
    return map;
  }, [projects]);

  const reloadBoard = async (overrides?: {
    cat?: "all" | NotificationCategory;
    mode?: "all" | NotificationChannelMode;
    st?: "all" | NotificationDeliveryStatus;
    proj?: string;
    q?: string;
  }) => {
    setRefreshing(true);
    setErrorMsg(null);
    const cat = overrides?.cat ?? categoryFilter;
    const mode = overrides?.mode ?? modeFilter;
    const st = overrides?.st ?? statusFilter;
    const proj = overrides?.proj ?? projectFilter;
    const q = overrides?.q ?? search;
    try {
      const next = await fetchNotificationHubBoard({
        projectId: proj === "all" ? undefined : Number(proj),
        category: cat === "all" ? undefined : cat,
        channelMode: mode === "all" ? undefined : mode,
        status: st === "all" ? undefined : st,
        search: q.trim() || undefined,
      });
      setBoard(next);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError
          ? err.message
          : "Failed to refresh notifications."
      );
    } finally {
      setRefreshing(false);
    }
  };

  const handleResend = async (
    log: NotificationLogItem,
    modeOverride?: NotificationChannelMode
  ) => {
    setErrorMsg(null);
    setSuccessMsg(null);
    setBusyId(`resend-${log.id}`);
    try {
      const res = await resendNotificationLog(log.id, modeOverride);
      if (res.whatsapp_url) {
        window.open(res.whatsapp_url, "_blank", "noopener,noreferrer");
      }
      setSuccessMsg(
        `Resent to ${log.recipient_name} (${res.log.status.replace(/_/g, " ")}).`
      );
      await reloadBoard();
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to resend message."
      );
    } finally {
      setBusyId(null);
    }
  };

  const handleRuleQuickUpdate = async (
    rule: NotificationRuleItem,
    updates: NotificationRuleUpdatePayload
  ) => {
    setErrorMsg(null);
    setSuccessMsg(null);
    setBusyId(`rule-${rule.id}`);
    try {
      const updated = await updateNotificationRule(rule.id, updates);
      setBoard((prev) => ({
        ...prev,
        rules: prev.rules.map((r) => (r.id === updated.id ? updated : r)),
      }));
      setEditingRuleId(null);
      setSuccessMsg(`Updated rule "${updated.title}".`);
    } catch (err) {
      setErrorMsg(
        err instanceof ApiError ? err.message : "Failed to update rule."
      );
    } finally {
      setBusyId(null);
    }
  };

  const handleToggleRuleRecipientRole = (
    rule: NotificationRuleItem,
    role: UserRole
  ) => {
    const current = rule.default_recipient_roles ?? [];
    if (rule.default_mode === "user_whatsapp") {
      void handleRuleQuickUpdate(rule, {
        default_recipient_roles: [role],
      });
      return;
    }
    const next = current.includes(role)
      ? current.filter((r) => r !== role)
      : [...current, role];
    if (next.length === 0) {
      setErrorMsg(
        "Select at least one recipient role for internal team notifications."
      );
      return;
    }
    void handleRuleQuickUpdate(rule, {
      default_recipient_roles: next,
    });
  };

  const buyerEventKeys = useMemo(() => {
    const keys = new Set<string>();
    for (const r of board.rules) {
      if (r.audience === "buyer") keys.add(r.event_key);
    }
    return keys;
  }, [board.rules]);

  const isCustomerLog = (log: NotificationLogItem): boolean => {
    if (buyerEventKeys.has(log.event_key)) return true;
    const role = (log.recipient_role ?? "").toLowerCase();
    return role === "buyer" || role === "customer" || role === "prospect";
  };

  const filteredRules = useMemo(() => {
    const q = search.trim().toLowerCase();
    return board.rules.filter((rule) => {
      if (categoryFilter !== "all" && rule.category !== categoryFilter) {
        return false;
      }
      if (!q) return true;
      return (
        rule.title.toLowerCase().includes(q) ||
        rule.event_key.toLowerCase().includes(q) ||
        rule.description.toLowerCase().includes(q)
      );
    });
  }, [board.rules, categoryFilter, search]);

  return (
    <div className="space-y-4">
      {/* Header & Provider Badge */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">
            Notifications Hub (WhatsApp & SMS)
          </h1>
          <p className="text-sm text-spr-text-secondary">
            Unified 3-mode communication audit log, 1-click resend, and Owner
            event channel rules.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full border border-spr-border bg-spr-surface px-3 py-1 text-xs font-medium text-spr-text-secondary">
            Gateway Mode:{" "}
            <strong className="text-spr-text-primary uppercase">
              {board.provider_mode}
            </strong>
          </span>
          <button
            type="button"
            onClick={() =>
              setSendPreset({
                title: "Send Custom Notification",
                eventKey: "internal_team_notice",
                projectId:
                  projectFilter !== "all"
                    ? Number(projectFilter)
                    : (projects[0]?.id ?? null),
                defaultMode: "user_whatsapp",
                isInternal: true,
                allowAudienceSwitch: true,
                defaultTargetRole: "project_owner",
                recipientName: "",
                recipientPhone: "",
                initialMessage: "",
              })
            }
            className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-3.5 py-2 text-xs font-semibold text-spr-text-inverse hover:bg-spr-accent-hover"
          >
            <Send className="h-3.5 w-3.5" />
            Send Message
          </button>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-4">
          <p className="text-xs text-spr-text-muted">Total Logged</p>
          <p className="mt-1 text-2xl font-semibold">{board.total_count}</p>
        </div>
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-4">
          <p className="text-xs text-spr-text-muted">Sent (SPR WA / SMS)</p>
          <p className="mt-1 text-2xl font-semibold text-spr-success">
            {board.sent_count}
          </p>
        </div>
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-4">
          <p className="text-xs text-spr-text-muted">SMS Fallback Triggered</p>
          <p className="mt-1 text-2xl font-semibold text-spr-warning">
            {board.fallback_sms_count}
          </p>
        </div>
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-4">
          <p className="text-xs text-spr-text-muted">User&apos;s WhatsApp</p>
          <p className="mt-1 text-2xl font-semibold text-spr-info">
            {board.user_whatsapp_count}
          </p>
        </div>
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-4">
          <p className="text-xs text-spr-text-muted">Failed</p>
          <p className="mt-1 text-2xl font-semibold text-spr-error">
            {board.failed_count}
          </p>
        </div>
      </div>

      {/* Sub-navigation Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setActiveTab("logs")}
            className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
              activeTab === "logs"
                ? "bg-spr-accent text-spr-text-inverse"
                : "border border-spr-border bg-spr-surface text-spr-text-secondary hover:text-spr-text-primary"
            }`}
          >
            <Bell className="h-3.5 w-3.5" />
            Delivery Audit Log ({board.logs.length})
          </button>
          {isOwner ? (
            <button
              type="button"
              onClick={() => setActiveTab("rules")}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                activeTab === "rules"
                  ? "bg-spr-accent text-spr-text-inverse"
                  : "border border-spr-border bg-spr-surface text-spr-text-secondary hover:text-spr-text-primary"
              }`}
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              Rules & Channel Settings ({board.rules.length})
            </button>
          ) : null}
        </div>
        <button
          type="button"
          onClick={() => void reloadBoard()}
          disabled={refreshing}
          className="inline-flex items-center gap-1.5 rounded-xl border border-spr-border bg-spr-surface px-3 py-1.5 text-xs font-medium text-spr-text-secondary hover:text-spr-text-primary"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
          />
          Refresh
        </button>
      </div>

      {/* Alerts */}
      {errorMsg ? (
        <div className="flex items-center gap-2 rounded-xl border border-spr-error/40 bg-spr-error/10 p-3 text-xs text-spr-error">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      ) : null}
      {successMsg ? (
        <div className="flex items-center gap-2 rounded-xl border border-spr-success/40 bg-spr-success/10 p-3 text-xs text-spr-success">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      ) : null}

      {/* Filter Toolbar */}
      <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-spr-border bg-spr-surface p-3">
        <div className="relative min-w-[200px] flex-1">
          <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-spr-text-muted" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && activeTab === "logs") {
                void reloadBoard();
              }
            }}
            placeholder={
              activeTab === "logs"
                ? "Search recipient name, phone, or message..."
                : "Filter event rules..."
            }
            className="w-full rounded-xl border border-spr-border bg-spr-subtle py-1.5 pl-8 pr-3 text-xs text-spr-text-primary focus:outline-none"
          />
        </div>
        <select
          value={categoryFilter}
          onChange={(e) => {
            const next = e.target.value as "all" | NotificationCategory;
            setCategoryFilter(next);
            if (activeTab === "logs") void reloadBoard({ cat: next });
          }}
          className="rounded-xl border border-spr-border bg-spr-subtle px-2.5 py-1.5 text-xs"
        >
          <option value="all">All Modules</option>
          {Object.entries(NOTIFICATION_CATEGORY_LABELS).map(([k, label]) => (
            <option key={k} value={k}>
              {label}
            </option>
          ))}
        </select>

        {activeTab === "logs" ? (
          <>
            <select
              value={projectFilter}
              onChange={(e) => {
                setProjectFilter(e.target.value);
                void reloadBoard({ proj: e.target.value });
              }}
              className="rounded-xl border border-spr-border bg-spr-subtle px-2.5 py-1.5 text-xs"
            >
              <option value="all">All Projects</option>
              {projects.map((p) => (
                <option key={p.id} value={String(p.id)}>
                  {p.name}
                </option>
              ))}
            </select>
            <select
              value={modeFilter}
              onChange={(e) => {
                const next = e.target.value as "all" | NotificationChannelMode;
                setModeFilter(next);
                void reloadBoard({ mode: next });
              }}
              className="rounded-xl border border-spr-border bg-spr-subtle px-2.5 py-1.5 text-xs"
            >
              <option value="all">All 3 Modes</option>
              <option value="spr_whatsapp_with_sms_fallback">
                SPR WA + SMS
              </option>
              <option value="user_whatsapp">User&apos;s WhatsApp</option>
              <option value="sms">SMS</option>
            </select>
            <select
              value={statusFilter}
              onChange={(e) => {
                const next = e.target.value as
                  | "all"
                  | NotificationDeliveryStatus;
                setStatusFilter(next);
                void reloadBoard({ st: next });
              }}
              className="rounded-xl border border-spr-border bg-spr-subtle px-2.5 py-1.5 text-xs"
            >
              <option value="all">All Statuses</option>
              {Object.entries(STATUS_BADGE).map(([k, meta]) => (
                <option key={k} value={k}>
                  {meta.label}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => void reloadBoard()}
              className="rounded-xl bg-spr-subtle px-3 py-1.5 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
            >
              Apply
            </button>
          </>
        ) : null}
      </div>

      {/* Tab 1: Delivery Audit Log */}
      {activeTab === "logs" ? (
        <div className="space-y-2.5">
          {board.logs.map((log) => {
            const st = STATUS_BADGE[log.status];
            return (
              <div
                key={log.id}
                className="rounded-2xl border border-spr-border bg-spr-surface p-4 text-xs"
              >
                <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-spr-text-primary">
                        {log.recipient_name}
                      </span>
                      <span className="font-mono text-spr-text-secondary">
                        +{log.recipient_phone}
                      </span>
                      <span className="rounded-md bg-spr-subtle px-2 py-0.5 text-[11px] font-medium text-spr-text-secondary">
                        {NOTIFICATION_CATEGORY_LABELS[log.category]} ·{" "}
                        {log.event_key}
                      </span>
                      {log.project_id ? (
                        <span className="rounded-md bg-spr-subtle px-2 py-0.5 text-[11px] text-spr-text-secondary">
                          {projectNameById[log.project_id] ??
                            `Project #${log.project_id}`}
                        </span>
                      ) : null}
                    </div>
                    <p className="mt-1.5 break-words text-xs text-spr-text-secondary">
                      {log.message_text}
                    </p>
                  </div>

                  <div className="flex shrink-0 flex-row items-center justify-between gap-2 sm:flex-col sm:items-end sm:gap-1">
                    <span
                      className={`whitespace-nowrap rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${st.className}`}
                    >
                      {st.label}
                    </span>
                    <span className="whitespace-nowrap text-[11px] text-spr-text-muted">
                      {CHANNEL_MODE_META[log.channel_mode].shortLabel} ·{" "}
                      {formatIst(log.created_at)}
                    </span>
                  </div>
                </div>

                {log.fallback_used && log.fallback_reason ? (
                  <p className="mt-2 rounded-lg bg-spr-warning/10 px-2.5 py-1 text-[11px] text-spr-warning">
                    SMS Fallback Reason: {log.fallback_reason}
                  </p>
                ) : null}
                {log.error_message ? (
                  <p className="mt-2 rounded-lg bg-spr-error/10 px-2.5 py-1 text-[11px] text-spr-error">
                    Error: {log.error_message}
                  </p>
                ) : null}

                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-spr-border/70 pt-2.5">
                  <span className="font-mono text-[11px] text-spr-text-muted">
                    Provider: {log.provider_name}
                    {log.provider_message_id
                      ? ` · ID: ${log.provider_message_id}`
                      : ""}
                    {log.resent_from_log_id
                      ? ` · Resent from #${log.resent_from_log_id}`
                      : ""}
                  </span>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {log.whatsapp_url ? (
                      <a
                        href={log.whatsapp_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-[11px] font-medium text-spr-text-primary hover:bg-spr-elevated"
                      >
                        <ExternalLink className="h-3 w-3" />
                        Open WhatsApp
                      </a>
                    ) : null}
                    <button
                      type="button"
                      disabled={busyId === `resend-${log.id}`}
                      onClick={() => void handleResend(log)}
                      className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-[11px] font-medium text-spr-text-primary hover:bg-spr-elevated"
                    >
                      {busyId === `resend-${log.id}` ? (
                        <Loader2 className="h-3 w-3 animate-spin" />
                      ) : (
                        <RotateCw className="h-3 w-3" />
                      )}
                      Resend
                    </button>
                    {!isCustomerLog(log) ? (
                      <button
                        type="button"
                        disabled={busyId === `resend-${log.id}`}
                        onClick={() =>
                          void handleResend(log, "user_whatsapp")
                        }
                        className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-[11px] font-medium text-spr-text-secondary hover:text-spr-text-primary"
                      >
                        <MessageSquare className="h-3 w-3" />
                        My WhatsApp
                      </button>
                    ) : null}
                    <button
                      type="button"
                      disabled={busyId === `resend-${log.id}`}
                      onClick={() => void handleResend(log, "sms")}
                      className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-[11px] font-medium text-spr-text-secondary hover:text-spr-text-primary"
                    >
                      <Smartphone className="h-3 w-3" />
                      SMS
                    </button>
                  </div>
                </div>
              </div>
            );
          })}

          {board.logs.length === 0 ? (
            <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center text-sm text-spr-text-secondary">
              No notifications match your filters yet. Use &quot;Send
              Message&quot; above or Share/Notify buttons on ERP workflows to
              dispatch notifications.
            </div>
          ) : null}
        </div>
      ) : null}

      {/* Tab 2: Owner Event Rules & Channel Settings */}
      {activeTab === "rules" && isOwner ? (
        <div className="space-y-2.5">
          {filteredRules.map((rule) => {
            const isEditing = editingRuleId === rule.id;
            return (
              <div
                key={rule.id}
                className="rounded-2xl border border-spr-border bg-spr-surface p-4 text-xs"
              >
                <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-spr-text-primary">
                        {rule.title}
                      </span>
                      <span className="rounded-md bg-spr-subtle px-2 py-0.5 font-mono text-[11px] text-spr-text-secondary">
                        {rule.event_key}
                      </span>
                      <span className="rounded-md bg-spr-subtle px-2 py-0.5 text-[11px] text-spr-text-secondary">
                        {NOTIFICATION_CATEGORY_LABELS[rule.category]}
                      </span>
                      {rule.audience === "buyer" ? (
                        <span className="rounded-md bg-spr-info/15 px-2 py-0.5 text-[11px] font-medium text-spr-info">
                          Real Customer (Official Only)
                        </span>
                      ) : null}
                      {rule.is_financial ? (
                        <span className="rounded-md bg-spr-warning/15 px-2 py-0.5 text-[11px] font-medium text-spr-warning">
                          Financial / Sensitive
                        </span>
                      ) : null}
                    </div>
                    <p className="text-spr-text-secondary">
                      {rule.description}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <select
                      disabled={busyId === `rule-${rule.id}`}
                      value={rule.default_mode}
                      onChange={(e) => {
                        const nextMode = e.target
                          .value as NotificationChannelMode;
                        const currentRoles = rule.default_recipient_roles ?? [];
                        const payload: NotificationRuleUpdatePayload = {
                          default_mode: nextMode,
                        };
                        if (
                          nextMode === "user_whatsapp" &&
                          currentRoles.length > 1
                        ) {
                          payload.default_recipient_roles = [currentRoles[0]];
                        }
                        void handleRuleQuickUpdate(rule, payload);
                      }}
                      className="rounded-xl border border-spr-border bg-spr-subtle px-2.5 py-1.5 text-xs font-medium"
                    >
                      <option value="spr_whatsapp_with_sms_fallback">
                        SPR WhatsApp (with SMS fallback)
                      </option>
                      {rule.audience !== "buyer" ? (
                        <option value="user_whatsapp">
                          Portal User&apos;s WhatsApp
                        </option>
                      ) : null}
                      <option value="sms">Direct SMS</option>
                    </select>
                    <button
                      type="button"
                      disabled={busyId === `rule-${rule.id}`}
                      onClick={() =>
                        void handleRuleQuickUpdate(rule, {
                          is_enabled: !rule.is_enabled,
                        })
                      }
                      className={`rounded-xl px-3 py-1.5 text-xs font-semibold ${
                        rule.is_enabled
                          ? "bg-spr-success/15 text-spr-success"
                          : "bg-spr-subtle text-spr-text-muted"
                      }`}
                    >
                      {rule.is_enabled ? "Enabled" : "Disabled"}
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        if (isEditing) {
                          setEditingRuleId(null);
                        } else {
                          setEditingRuleId(rule.id);
                          setRWaTpl(rule.whatsapp_template_name ?? "");
                          setRSmsTpl(rule.sms_dlt_template_id ?? "");
                          setRMsgTpl(rule.message_template);
                        }
                      }}
                      className="rounded-xl border border-spr-border bg-spr-subtle px-2.5 py-1.5 text-xs font-medium text-spr-text-secondary hover:text-spr-text-primary"
                    >
                      {isEditing ? "Cancel" : "Templates"}
                    </button>
                  </div>
                </div>

                {rule.audience === "internal_team" ||
                rule.audience === "mixed" ? (
                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-spr-border/70 pt-2.5">
                    <div className="space-y-0.5">
                      <span className="text-[11px] font-semibold text-spr-text-primary">
                        Internal Target Recipient
                        {rule.default_mode === "user_whatsapp" ? "" : "(s)"}
                      </span>
                      <p className="text-[10px] text-spr-text-muted">
                        {rule.default_mode === "user_whatsapp"
                          ? "User WhatsApp targets 1 recipient role per message. Project Owner defaults to Owner if unassigned."
                          : "Select one or more internal roles for SPR WhatsApp / SMS delivery. Project Owner defaults to Owner if unassigned."}
                      </p>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {INTERNAL_ROLE_ORDER.map((r) => {
                        const selected = (
                          rule.default_recipient_roles ?? []
                        ).includes(r);
                        return (
                          <button
                            key={r}
                            type="button"
                            disabled={busyId === `rule-${rule.id}`}
                            onClick={() =>
                              handleToggleRuleRecipientRole(rule, r)
                            }
                            className={`rounded-lg border px-2.5 py-1 text-[11px] font-medium transition ${
                              selected
                                ? "border-spr-accent bg-spr-accent/15 text-spr-accent"
                                : "border-spr-border bg-spr-subtle text-spr-text-secondary hover:text-spr-text-primary"
                            }`}
                          >
                            {INTERNAL_ROLE_LABELS[r]}
                            {r === "project_owner" ? " (or Owner)" : ""}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                ) : null}

                {isEditing ? (
                  <div className="mt-3 space-y-2.5 border-t border-spr-border pt-3">
                    <div className="grid gap-2 sm:grid-cols-2">
                      <div>
                        <label className="mb-1 block text-[11px] font-medium text-spr-text-secondary">
                          Official WhatsApp Template Name
                        </label>
                        <input
                          type="text"
                          value={rWaTpl}
                          onChange={(e) => setRWaTpl(e.target.value)}
                          className="w-full rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1.5 font-mono text-xs"
                        />
                      </div>
                      <div>
                        <label className="mb-1 block text-[11px] font-medium text-spr-text-secondary">
                          DLT SMS Template ID
                        </label>
                        <input
                          type="text"
                          value={rSmsTpl}
                          onChange={(e) => setRSmsTpl(e.target.value)}
                          className="w-full rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1.5 font-mono text-xs"
                        />
                      </div>
                    </div>
                    <div>
                      <label className="mb-1 block text-[11px] font-medium text-spr-text-secondary">
                        Message Template (supports &#123;placeholders&#125;)
                      </label>
                      <textarea
                        rows={2}
                        value={rMsgTpl}
                        onChange={(e) => setRMsgTpl(e.target.value)}
                        className="w-full rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1.5 text-xs"
                      />
                    </div>
                    <div className="flex justify-end">
                      <button
                        type="button"
                        disabled={busyId === `rule-${rule.id}`}
                        onClick={() =>
                          void handleRuleQuickUpdate(rule, {
                            whatsapp_template_name: rWaTpl.trim() || null,
                            sms_dlt_template_id: rSmsTpl.trim() || null,
                            message_template: rMsgTpl.trim(),
                          })
                        }
                        className="rounded-lg bg-spr-accent px-3.5 py-1.5 text-xs font-semibold text-spr-text-inverse hover:bg-spr-accent-hover"
                      >
                        Save Templates
                      </button>
                    </div>
                  </div>
                ) : null}
              </div>
            );
          })}
        </div>
      ) : null}

      {sendPreset ? (
        <SendNotificationModal
          preset={sendPreset}
          projects={projects}
          onClose={() => setSendPreset(null)}
          onDispatched={() => {
            void reloadBoard();
          }}
        />
      ) : null}
    </div>
  );
}

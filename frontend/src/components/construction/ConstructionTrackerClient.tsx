"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Image from "next/image";
import {
  AlertCircle,
  Camera,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Circle,
  Clock,
  HardHat,
  Layers,
  Loader2,
  Search,
  Send,
  ShieldCheck,
  Users,
  X,
} from "lucide-react";
import { useActiveProject } from "@/context/ActiveProjectContext";
import {
  SendNotificationModal,
  SendNotificationPreset,
} from "@/components/notifications/SendNotificationModal";
import { ManageMasterLink } from "@/components/ui/ManageMasterLink";
import {
  fetchProjectConstructionBoard,
  logSiteProgress,
  uploadSiteLogPhoto,
  verifyProjectMilestone,
} from "@/controllers/constructionController";
import {
  MilestoneStatus,
  ProjectConstructionBoard,
  ProjectMilestone,
  ProjectSummary,
  UserRole,
} from "@/models/models";
import { ApiError } from "@/utils/api";

const PUBLIC_API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const STATUS_STYLE: Record<
  MilestoneStatus,
  { label: string; badgeClass: string }
> = {
  not_started: {
    label: "Pending",
    badgeClass: "bg-spr-subtle text-spr-text-muted",
  },
  in_progress: {
    label: "In Progress",
    badgeClass: "bg-spr-warning/15 text-spr-warning",
  },
  completed: {
    label: "Completed",
    badgeClass: "bg-spr-success/15 text-spr-success",
  },
};

type StatusFilter = "all" | "in_progress" | "needs_verify" | "not_started" | "completed";

interface MilestoneGroup {
  key: string;
  title: string;
  subtitle: string;
  order: number;
  milestones: ProjectMilestone[];
}

export function ConstructionTrackerClient({
  projects,
  initialBoard,
  userRole,
}: {
  projects: ProjectSummary[];
  initialBoard: ProjectConstructionBoard | null;
  userRole: UserRole;
}) {
  const { activeProjectId } = useActiveProject();
  const lastProjectIdRef = useRef<number>(initialBoard?.project_id ?? 0);
  const [board, setBoard] = useState<ProjectConstructionBoard | null>(
    initialBoard
  );
  const [loadingBoard, setLoadingBoard] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [floorFilter, setFloorFilter] = useState<string>("all");
  const [collapsedOverrides, setCollapsedOverrides] = useState<
    Record<string, boolean>
  >({});
  const [error, setError] = useState<string | null>(null);
  const [modalError, setModalError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [selectedPhoto, setSelectedPhoto] = useState<{
    imageUrl: string;
    title: string;
    stageName: string;
    capturedAt: string;
  } | null>(null);

  const [activeMilestone, setActiveMilestone] =
    useState<ProjectMilestone | null>(null);
  const [logDate, setLogDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [percentage, setPercentage] = useState(0);
  const [masons, setMasons] = useState("4");
  const [helpers, setHelpers] = useState("6");
  const [electricians, setElectricians] = useState("0");
  const [plumbers, setPlumbers] = useState("0");
  const [notes, setNotes] = useState("");
  const [caption, setCaption] = useState("");
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [notifyPreset, setNotifyPreset] =
    useState<SendNotificationPreset | null>(null);

  const canLog =
    userRole === "owner" ||
    userRole === "project_owner" ||
    userRole === "site_engineer";
  const canVerify = userRole === "owner" || userRole === "project_owner";

  const floorOptions = useMemo(() => {
    if (!board) return [];
    const seen = new Map<number, { id: number; name: string; num: number }>();
    board.milestones.forEach((m) => {
      if (m.floor_id !== null && m.floor_name) {
        seen.set(m.floor_id, {
          id: m.floor_id,
          name: m.floor_name,
          num: m.floor_number ?? 0,
        });
      }
    });
    return Array.from(seen.values()).sort((a, b) => a.num - b.num);
  }, [board]);

  const statusCounts = useMemo(() => {
    const items = board?.milestones ?? [];
    return {
      all: items.length,
      in_progress: items.filter((m) => m.status === "in_progress").length,
      needs_verify: items.filter(
        (m) => m.completion_percentage >= 100 && !m.is_verified
      ).length,
      not_started: items.filter((m) => m.status === "not_started").length,
      completed: items.filter((m) => m.status === "completed").length,
    };
  }, [board]);

  const filteredGroups = useMemo<MilestoneGroup[]>(() => {
    if (!board) return [];
    const q = searchQuery.trim().toLowerCase();

    const matchesFilter = (m: ProjectMilestone) => {
      if (floorFilter === "project" && m.scope !== "project") return false;
      if (
        floorFilter !== "all" &&
        floorFilter !== "project" &&
        String(m.floor_id ?? "") !== floorFilter
      ) {
        return false;
      }
      if (statusFilter === "in_progress" && m.status !== "in_progress")
        return false;
      if (
        statusFilter === "needs_verify" &&
        !(m.completion_percentage >= 100 && !m.is_verified)
      ) {
        return false;
      }
      if (statusFilter === "not_started" && m.status !== "not_started")
        return false;
      if (statusFilter === "completed" && m.status !== "completed")
        return false;

      if (q) {
        const floorText = (m.floor_name ?? "project-wide").toLowerCase();
        return (
          m.stage_name.toLowerCase().includes(q) || floorText.includes(q)
        );
      }
      return true;
    };

    const groupsMap = new Map<string, MilestoneGroup>();
    for (const m of board.milestones) {
      if (!matchesFilter(m)) continue;

      let key: string;
      let title: string;
      let subtitle: string;
      let order: number;

      if (m.scope === "project") {
        if (m.sequence_order <= 3) {
          key = "project_substructure";
          title = "Foundation & Substructure";
          subtitle = "Project-wide initial stages";
          order = -100;
        } else {
          key = "project_finishing";
          title = "Terrace, Lift & Handover";
          subtitle = "Project-wide finishing stages";
          order = 1000;
        }
      } else {
        key = `floor_${m.floor_id ?? 0}`;
        title = m.floor_name ?? "Floor";
        subtitle = "Floor-wise stages";
        order = (m.floor_number ?? 0) + 10;
      }

      const existing = groupsMap.get(key);
      if (existing) {
        existing.milestones.push(m);
      } else {
        groupsMap.set(key, {
          key,
          title,
          subtitle,
          order,
          milestones: [m],
        });
      }
    }

    return Array.from(groupsMap.values())
      .map((g) => ({
        ...g,
        milestones: [...g.milestones].sort(
          (a, b) => a.sequence_order - b.sequence_order
        ),
      }))
      .sort((a, b) => a.order - b.order);
  }, [board, floorFilter, statusFilter, searchQuery]);

  const hasActiveFilter =
    Boolean(searchQuery.trim()) ||
    statusFilter !== "all" ||
    floorFilter !== "all";

  const isGroupExpanded = (group: MilestoneGroup): boolean => {
    if (hasActiveFilter) {
      return collapsedOverrides[group.key] !== false;
    }
    if (group.key in collapsedOverrides) {
      return collapsedOverrides[group.key];
    }
    const hasActionable = group.milestones.some(
      (m) =>
        m.status === "in_progress" ||
        (m.completion_percentage >= 100 && !m.is_verified)
    );
    if (hasActionable) return true;
    return filteredGroups[0]?.key === group.key;
  };

  const toggleGroup = (group: MilestoneGroup) => {
    const current = isGroupExpanded(group);
    setCollapsedOverrides((prev) => ({ ...prev, [group.key]: !current }));
  };

  const handleExpandAll = (expand: boolean) => {
    const next: Record<string, boolean> = {};
    filteredGroups.forEach((g) => {
      next[g.key] = expand;
    });
    setCollapsedOverrides(next);
  };

  const handleSelectProject = useCallback(async (projectId: number) => {
    setLoadingBoard(true);
    setError(null);
    setSuccessMsg(null);
    setFloorFilter("all");
    setCollapsedOverrides({});
    try {
      const next = await fetchProjectConstructionBoard(projectId);
      setBoard(next);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Failed to load construction board."
      );
    } finally {
      setLoadingBoard(false);
    }
  }, []);

  useEffect(() => {
    if (!activeProjectId || activeProjectId === lastProjectIdRef.current) return;
    lastProjectIdRef.current = activeProjectId;
    void handleSelectProject(activeProjectId);
  }, [activeProjectId, handleSelectProject]);

  const openLogModal = (milestone: ProjectMilestone) => {
    setActiveMilestone(milestone);
    setPercentage(milestone.completion_percentage);
    setNotes("");
    setCaption("");
    setSelectedFiles([]);
    setModalError(null);
  };

  const handleSubmitLog = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!board || !activeMilestone) return;
    setSubmitting(true);
    setModalError(null);

    try {
      const createdLog = await logSiteProgress(board.project_id, {
        milestone_id: activeMilestone.id,
        log_date: logDate,
        completion_percentage: percentage,
        masons_count: Number(masons) || 0,
        helpers_count: Number(helpers) || 0,
        electricians_count: Number(electricians) || 0,
        plumbers_count: Number(plumbers) || 0,
        notes: notes || null,
      });

      for (const file of selectedFiles) {
        await uploadSiteLogPhoto(
          createdLog.id,
          file,
          caption || `${activeMilestone.stage_name} site update`
        );
      }

      const refreshed = await fetchProjectConstructionBoard(board.project_id);
      setBoard(refreshed);
      setSuccessMsg(
        `Saved progress update (${percentage}%) for ${activeMilestone.stage_name}.`
      );
      setActiveMilestone(null);
    } catch (err) {
      setModalError(
        err instanceof ApiError ? err.message : "Failed to save site log."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerify = async (milestoneId: number) => {
    if (!board) return;
    setError(null);
    setSuccessMsg(null);
    const target = board.milestones.find((m) => m.id === milestoneId);
    try {
      await verifyProjectMilestone(board.project_id, milestoneId);
      const refreshed = await fetchProjectConstructionBoard(board.project_id);
      setBoard(refreshed);
      setSuccessMsg(
        `Verified & locked "${target?.stage_name ?? "milestone"}"${target?.floor_name ? ` (${target.floor_name})` : ""}. Linked payouts & buyer demand triggers are now unlocked.`
      );
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to verify milestone."
      );
    }
  };

  if (projects.length === 0 || !board) {
    return (
      <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center text-sm text-spr-text-secondary">
        No projects available yet. Create a project first to track construction
        milestones.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-semibold">
              Daily Site Work &amp; Progress
            </h1>
            {!canLog && !canVerify && (
              <span className="rounded-full bg-spr-subtle px-2.5 py-0.5 text-[11px] font-medium text-spr-text-secondary">
                View-only
              </span>
            )}
          </div>
          <p className="text-sm text-spr-text-secondary">
            Floor-wise work done %, daily worker counts, and site photos.
          </p>
        </div>
        <ManageMasterLink
          tab="stages"
          isOwner={userRole === "owner"}
          label="Edit work stages"
          className="rounded-xl border border-spr-border bg-spr-surface px-3 py-2 text-xs shadow-xs hover:bg-spr-subtle hover:no-underline"
        />
      </div>

      {successMsg && (
        <div className="flex items-center justify-between gap-2 rounded-xl border border-spr-success/40 bg-spr-success/10 p-3 text-sm text-spr-success">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{successMsg}</span>
          </div>
          <button
            type="button"
            aria-label="Dismiss"
            onClick={() => setSuccessMsg(null)}
            className="rounded p-1 hover:bg-spr-success/15"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Project Completion Summary */}
      <section className="rounded-2xl border border-spr-border bg-spr-surface p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-xs text-spr-text-muted">
              {board.project_code}
            </p>
            <h2 className="text-lg font-semibold">{board.project_name}</h2>
          </div>
          <div className="flex items-center gap-4 text-xs">
            <span className="rounded-full bg-spr-success/15 px-3 py-1 font-medium text-spr-success">
              {board.completed_milestones} Done
            </span>
            <span className="rounded-full bg-spr-warning/15 px-3 py-1 font-medium text-spr-warning">
              {board.in_progress_milestones} Active
            </span>
            <span className="rounded-full bg-spr-subtle px-3 py-1 font-medium text-spr-text-secondary">
              {board.total_milestones} Total Stages
            </span>
          </div>
        </div>

        <div className="mt-4 space-y-1.5">
          <div className="flex justify-between text-xs font-medium">
            <span className="text-spr-text-secondary">Overall Progress</span>
            <span>{board.overall_completion_percentage}%</span>
          </div>
          <div className="h-3 w-full overflow-hidden rounded-full bg-spr-subtle">
            <div
              className="h-full rounded-full bg-spr-accent transition-all"
              style={{ width: `${board.overall_completion_percentage}%` }}
            />
          </div>
        </div>
      </section>

      {/* Filters & Search Toolbar */}
      <section className="space-y-3 rounded-2xl border border-spr-border bg-spr-surface p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-spr-text-muted" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search stage or floor (e.g. Slab, Brickwork, 2nd Floor)..."
              className="w-full rounded-xl border border-spr-border bg-spr-subtle py-2 pr-3 pl-9 text-sm text-spr-text-primary placeholder:text-spr-text-muted focus:border-spr-accent focus:outline-none"
            />
          </div>

          <select
            value={floorFilter}
            onChange={(e) => setFloorFilter(e.target.value)}
            className="rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs font-medium text-spr-text-primary"
          >
            <option value="all">All Levels & Stages</option>
            <option value="project">Project-Wide Only</option>
            {floorOptions.map((f) => (
              <option key={f.id} value={String(f.id)}>
                {f.name}
              </option>
            ))}
          </select>

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => handleExpandAll(true)}
              className="rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs font-medium text-spr-text-secondary hover:text-spr-text-primary"
            >
              Expand All
            </button>
            <button
              type="button"
              onClick={() => handleExpandAll(false)}
              className="rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs font-medium text-spr-text-secondary hover:text-spr-text-primary"
            >
              Collapse
            </button>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {(
            [
              { id: "all", label: "All", count: statusCounts.all },
              {
                id: "in_progress",
                label: "In Progress",
                count: statusCounts.in_progress,
              },
              {
                id: "needs_verify",
                label: "Needs Verification",
                count: statusCounts.needs_verify,
              },
              {
                id: "not_started",
                label: "Pending",
                count: statusCounts.not_started,
              },
              {
                id: "completed",
                label: "Completed",
                count: statusCounts.completed,
              },
            ] as const
          ).map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setStatusFilter(tab.id)}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-medium transition ${
                statusFilter === tab.id
                  ? "bg-spr-inverse text-spr-text-inverse"
                  : "bg-spr-subtle text-spr-text-secondary hover:text-spr-text-primary"
              }`}
            >
              <span>{tab.label}</span>
              <span
                className={`rounded-full px-1.5 py-0.5 text-[10px] font-semibold ${
                  statusFilter === tab.id
                    ? "bg-spr-surface/20 text-spr-text-inverse"
                    : "bg-spr-surface text-spr-text-muted"
                }`}
              >
                {tab.count}
              </span>
            </button>
          ))}
        </div>
      </section>

      {/* Grouped Construction Sequence Checklist */}
      {loadingBoard ? (
        <div className="flex items-center gap-2 rounded-2xl border border-spr-border bg-spr-surface p-8 text-sm text-spr-text-muted">
          <Loader2 className="h-4 w-4 animate-spin" />
          Loading milestones...
        </div>
      ) : filteredGroups.length === 0 ? (
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center text-sm text-spr-text-secondary">
          No milestones match your current filter.{" "}
          <button
            type="button"
            onClick={() => {
              setSearchQuery("");
              setStatusFilter("all");
              setFloorFilter("all");
            }}
            className="font-medium text-spr-text-link hover:underline"
          >
            Reset filters
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          {filteredGroups.map((group) => {
            const expanded = isGroupExpanded(group);
            const doneCount = group.milestones.filter(
              (m) => m.completion_percentage >= 100
            ).length;
            const activeCount = group.milestones.filter(
              (m) => m.status === "in_progress"
            ).length;
            const unverifiedCount = group.milestones.filter(
              (m) => m.completion_percentage >= 100 && !m.is_verified
            ).length;
            const groupPct = Math.round(
              group.milestones.reduce(
                (acc, m) => acc + m.completion_percentage,
                0
              ) / group.milestones.length
            );

            return (
              <section
                key={group.key}
                className="overflow-hidden rounded-2xl border border-spr-border bg-spr-surface"
              >
                <button
                  type="button"
                  onClick={() => toggleGroup(group)}
                  className="flex w-full flex-wrap items-center justify-between gap-3 px-4 py-3.5 text-left transition hover:bg-spr-subtle/60"
                >
                  <div className="flex items-center gap-3">
                    {expanded ? (
                      <ChevronDown className="h-4 w-4 shrink-0 text-spr-text-muted" />
                    ) : (
                      <ChevronRight className="h-4 w-4 shrink-0 text-spr-text-muted" />
                    )}
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-spr-subtle text-spr-accent">
                      <Layers className="h-4 w-4" />
                    </div>
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="text-sm font-semibold text-spr-text-primary">
                          {group.title}
                        </h3>
                        {activeCount > 0 && (
                          <span className="rounded-full bg-spr-warning/15 px-2 py-0.5 text-[10px] font-semibold text-spr-warning">
                            {activeCount} Active
                          </span>
                        )}
                        {unverifiedCount > 0 && (
                          <span className="rounded-full bg-spr-info/15 px-2 py-0.5 text-[10px] font-semibold text-spr-info">
                            {unverifiedCount} To Verify
                          </span>
                        )}
                      </div>
                      <p className="text-[11px] text-spr-text-muted">
                        {doneCount} of {group.milestones.length} stages complete
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-3">
                    <div className="hidden w-28 sm:block">
                      <div className="h-2 w-full overflow-hidden rounded-full bg-spr-subtle">
                        <div
                          className="h-full rounded-full bg-spr-accent"
                          style={{ width: `${groupPct}%` }}
                        />
                      </div>
                    </div>
                    <span className="w-10 text-right font-mono text-xs font-semibold text-spr-text-primary">
                      {groupPct}%
                    </span>
                  </div>
                </button>

                {expanded && (
                  <div className="divide-y divide-spr-border border-t border-spr-border">
                    {group.milestones.map((m) => {
                      const style = STATUS_STYLE[m.status];
                      const lockedForUser =
                        m.is_verified &&
                        userRole !== "owner" &&
                        userRole !== "project_owner";

                      return (
                        <div
                          key={m.id}
                          className="flex flex-col gap-3 px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
                        >
                          <div className="flex min-w-0 items-center gap-3">
                            {m.status === "completed" ? (
                              <CheckCircle2 className="h-4 w-4 shrink-0 text-spr-success" />
                            ) : m.status === "in_progress" ? (
                              <Clock className="h-4 w-4 shrink-0 text-spr-warning" />
                            ) : (
                              <Circle className="h-4 w-4 shrink-0 text-spr-text-muted" />
                            )}
                            <div className="min-w-0">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="text-sm font-medium text-spr-text-primary">
                                  {m.stage_name}
                                </span>
                                {m.is_verified && (
                                  <span className="inline-flex items-center gap-1 rounded-full bg-spr-info/15 px-2 py-0.5 text-[10px] font-semibold text-spr-info">
                                    <ShieldCheck className="h-3 w-3" />
                                    Verified
                                  </span>
                                )}
                                <span
                                  className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${style.badgeClass}`}
                                >
                                  {style.label}
                                </span>
                              </div>
                            </div>
                          </div>

                          <div className="flex flex-wrap items-center justify-between gap-3 sm:justify-end">
                            <div className="flex items-center gap-2">
                              <div className="h-1.5 w-24 overflow-hidden rounded-full bg-spr-subtle">
                                <div
                                  className="h-full rounded-full bg-spr-accent"
                                  style={{
                                    width: `${m.completion_percentage}%`,
                                  }}
                                />
                              </div>
                              <span className="w-9 text-right font-mono text-xs font-semibold">
                                {m.completion_percentage}%
                              </span>
                            </div>

                            <div className="flex items-center gap-2">
                              {canVerify &&
                                m.completion_percentage >= 100 &&
                                !m.is_verified && (
                                  <button
                                    type="button"
                                    onClick={() => void handleVerify(m.id)}
                                    className="inline-flex items-center gap-1 rounded-lg border border-spr-info/40 bg-spr-info/10 px-2.5 py-1.5 text-xs font-medium text-spr-info hover:bg-spr-info/20"
                                  >
                                    <CheckCircle2 className="h-3.5 w-3.5" />
                                    Approve (100%)
                                  </button>
                                )}

                              {canLog &&
                                m.completion_percentage >= 100 &&
                                !m.is_verified && (
                                  <button
                                    type="button"
                                    onClick={() =>
                                      setNotifyPreset({
                                        title: "Notify Project Owner / Owner",
                                        eventKey: "milestone_100_verify",
                                        projectId: m.project_id,
                                        defaultMode: "user_whatsapp",
                                        isInternal: true,
                                        defaultTargetRole: "project_owner",
                                        recipientName: "Project Owner / Owner",
                                        recipientPhone: "",
                                        recipientRole: "project_owner",
                                        referenceType: "project_milestone",
                                        referenceId: m.id,
                                        initialMessage: `Action Required (${board?.project_name ?? "SPR Project"}): ${m.floor_name ? `${m.floor_name} · ${m.stage_name}` : m.stage_name} is 100% done. Please check site photos and click Approve (100%) in Daily Site Work.`,
                                      })
                                    }
                                    className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1.5 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                                  >
                                    <Send className="h-3.5 w-3.5 text-spr-accent" />
                                    Notify Owner
                                  </button>
                                )}

                              {canLog && !lockedForUser && (
                                <button
                                  type="button"
                                  onClick={() => openLogModal(m)}
                                  className="inline-flex items-center gap-1.5 rounded-lg bg-spr-accent px-3 py-1.5 text-xs font-medium text-spr-text-inverse transition hover:bg-spr-accent-hover"
                                >
                                  <HardHat className="h-3.5 w-3.5" />
                                  {m.completion_percentage > 0
                                    ? "Update"
                                    : "Log"}
                                </button>
                              )}

                              {lockedForUser && (
                                <span className="text-[11px] text-spr-text-muted">
                                  Locked
                                </span>
                              )}
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </section>
            );
          })}
        </div>
      )}

      {/* Recent Site Logs & Photos */}
      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <div className="mb-4 flex items-center gap-2">
          <Clock className="h-5 w-5 text-spr-accent" />
          <h2 className="text-base font-semibold">
            Recent Site Logs & Timestamped Photos
          </h2>
        </div>

        {board.recent_logs.length === 0 ? (
          <p className="text-sm text-spr-text-muted">
            No site logs recorded yet for this project.
          </p>
        ) : (
          <div className="space-y-4">
            {board.recent_logs.map((log) => (
              <div
                key={log.id}
                className="rounded-xl border border-spr-border bg-spr-subtle p-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-semibold">
                      {log.floor_name ? `${log.floor_name} · ` : ""}
                      {log.stage_name} ({log.completion_percentage}%)
                    </p>
                    <p className="text-xs text-spr-text-muted">
                      Logged by {log.logged_by_name} on {log.log_date}
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 text-[11px] text-spr-text-secondary">
                    <span className="inline-flex items-center gap-1 rounded-full bg-spr-surface px-2.5 py-1">
                      <Users className="h-3 w-3 text-spr-accent" />
                      Masons: {log.masons_count} · Helpers: {log.helpers_count}
                      {log.electricians_count > 0
                        ? ` · Elec: ${log.electricians_count}`
                        : ""}
                      {log.plumbers_count > 0
                        ? ` · Plumb: ${log.plumbers_count}`
                        : ""}
                    </span>
                  </div>
                </div>

                {log.notes && (
                  <p className="mt-2 text-sm text-spr-text-secondary">
                    {log.notes}
                  </p>
                )}

                {log.photos.length > 0 && (
                  <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                    {log.photos.map((photo) => {
                      const capturedLabel = new Date(
                        photo.captured_at
                      ).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" });
                      return (
                        <button
                          key={photo.id}
                          type="button"
                          onClick={() =>
                            setSelectedPhoto({
                              imageUrl: `${PUBLIC_API_URL}${photo.image_url}`,
                              title: photo.caption ?? photo.original_filename,
                              stageName: log.stage_name,
                              capturedAt: capturedLabel,
                            })
                          }
                          className="overflow-hidden rounded-xl border border-spr-border bg-spr-surface text-left transition hover:border-spr-accent hover:bg-spr-elevated"
                        >
                          <Image
                            src={`${PUBLIC_API_URL}${photo.image_url}`}
                            alt={photo.caption ?? photo.original_filename}
                            width={320}
                            height={200}
                            unoptimized
                            className="h-28 w-full object-cover"
                          />
                          <div className="p-2">
                            <p className="truncate text-[11px] font-medium">
                              {photo.caption ?? photo.original_filename}
                            </p>
                            <p className="text-[10px] text-spr-text-muted">
                              {capturedLabel}
                            </p>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Mobile-First Progress Log Modal */}
      {activeMilestone && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="log-progress-modal-title"
          className="fixed inset-0 z-50 flex items-end justify-center bg-spr-inverse/60 p-0 sm:items-center sm:p-4"
        >
          <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-2xl border border-spr-border bg-spr-surface p-6 sm:rounded-2xl">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-medium text-spr-text-muted">
                  {activeMilestone.floor_name ?? "Project-Wide"}
                </p>
                <h2 id="log-progress-modal-title" className="text-lg font-semibold">
                  Log Progress: {activeMilestone.stage_name}
                </h2>
              </div>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setActiveMilestone(null)}
                className="rounded-lg border border-spr-border bg-spr-subtle p-1.5"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {modalError && (
              <div className="mt-4 flex items-center gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{modalError}</span>
              </div>
            )}

            <form onSubmit={handleSubmitLog} className="mt-5 space-y-4">
              <div className="space-y-2">
                <div className="flex justify-between text-xs font-medium">
                  <span>Stage Completion %</span>
                  <span className="font-mono text-sm font-semibold text-spr-accent">
                    {percentage}%
                  </span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={100}
                  step={5}
                  value={percentage}
                  onChange={(e) => setPercentage(Number(e.target.value))}
                  className="w-full"
                />
                <div className="grid grid-cols-5 gap-1.5">
                  {[0, 25, 50, 75, 100].map((val) => (
                    <button
                      key={val}
                      type="button"
                      onClick={() => setPercentage(val)}
                      className={`rounded-lg py-1.5 text-xs font-medium ${
                        percentage === val
                          ? "bg-spr-inverse text-spr-text-inverse"
                          : "border border-spr-border bg-spr-subtle text-spr-text-secondary"
                      }`}
                    >
                      {val}%
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="space-y-1 sm:col-span-2">
                  <label
                    htmlFor="progress-log-date"
                    className="block text-xs text-spr-text-muted"
                  >
                    Log Date
                  </label>
                  <input
                    id="progress-log-date"
                    type="date"
                    required
                    value={logDate}
                    onChange={(e) => setLogDate(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label
                    htmlFor="progress-masons"
                    className="block text-xs text-spr-text-muted"
                  >
                    Masons
                  </label>
                  <input
                    id="progress-masons"
                    type="number"
                    min={0}
                    value={masons}
                    onChange={(e) => setMasons(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label
                    htmlFor="progress-helpers"
                    className="block text-xs text-spr-text-muted"
                  >
                    Helpers
                  </label>
                  <input
                    id="progress-helpers"
                    type="number"
                    min={0}
                    value={helpers}
                    onChange={(e) => setHelpers(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label
                    htmlFor="progress-electricians"
                    className="block text-xs text-spr-text-muted"
                  >
                    Electricians
                  </label>
                  <input
                    id="progress-electricians"
                    type="number"
                    min={0}
                    value={electricians}
                    onChange={(e) => setElectricians(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label
                    htmlFor="progress-plumbers"
                    className="block text-xs text-spr-text-muted"
                  >
                    Plumbers
                  </label>
                  <input
                    id="progress-plumbers"
                    type="number"
                    min={0}
                    value={plumbers}
                    onChange={(e) => setPlumbers(e.target.value)}
                    className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="progress-work-notes"
                  className="block text-xs text-spr-text-muted"
                >
                  Site Work Notes
                </label>
                <textarea
                  id="progress-work-notes"
                  rows={2}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Describe work completed, concrete batch, or site observations..."
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
              </div>

              <div className="space-y-2 rounded-xl border border-dashed border-spr-border bg-spr-subtle p-3">
                <label className="flex cursor-pointer items-center justify-center gap-2 text-sm font-medium text-spr-text-primary">
                  <Camera className="h-4 w-4 text-spr-accent" />
                  <span>
                    {selectedFiles.length > 0
                      ? `${selectedFiles.length} photo(s) selected`
                      : "Capture / Upload Site Photos"}
                  </span>
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    capture="environment"
                    multiple
                    onChange={(e) =>
                      setSelectedFiles(Array.from(e.target.files ?? []))
                    }
                    className="hidden"
                  />
                </label>
                {selectedFiles.length > 0 && (
                  <input
                    type="text"
                    value={caption}
                    onChange={(e) => setCaption(e.target.value)}
                    placeholder="Photo caption (optional)"
                    className="w-full rounded-lg border border-spr-border bg-spr-surface px-3 py-1.5 text-xs"
                  />
                )}
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-3 text-sm font-medium text-spr-text-inverse transition hover:bg-spr-accent-hover disabled:opacity-60"
              >
                {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
                {submitting ? "Saving Daily Site Log..." : "Submit Site Log"}
              </button>
            </form>
          </div>
        </div>
      )}

      {/* Site Photo Lightbox */}
      {selectedPhoto && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Site photo preview"
          className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/75 p-4"
        >
          <div className="w-full max-w-2xl rounded-2xl border border-spr-border bg-spr-surface p-4">
            <div className="mb-3 flex items-center justify-between gap-3">
              <div>
                <p className="font-mono text-xs text-spr-accent">
                  {selectedPhoto.stageName} · {selectedPhoto.capturedAt}
                </p>
                <h3 className="text-sm font-semibold">{selectedPhoto.title}</h3>
              </div>
              <button
                type="button"
                aria-label="Close"
                onClick={() => setSelectedPhoto(null)}
                className="rounded-lg border border-spr-border bg-spr-subtle p-1.5"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <Image
              src={selectedPhoto.imageUrl}
              alt={selectedPhoto.title}
              width={800}
              height={540}
              unoptimized
              className="max-h-[70vh] w-full rounded-xl bg-spr-subtle object-contain"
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

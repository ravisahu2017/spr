"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowRight,
  Building2,
  Calendar,
  Layers,
  Loader2,
  MapPin,
  Plus,
  Search,
  X,
} from "lucide-react";
import { createProject } from "@/controllers/projectController";
import { useActiveProject } from "@/context/ActiveProjectContext";
import {
  ProjectStatus,
  ProjectSummary,
  UserRole,
} from "@/models/models";
import { ApiError } from "@/utils/api";

const STATUS_BADGE: Record<
  ProjectStatus,
  { label: string; className: string }
> = {
  planning: {
    label: "Planning",
    className: "bg-spr-info/15 text-spr-info",
  },
  under_construction: {
    label: "Under Construction",
    className: "bg-spr-warning/15 text-spr-warning",
  },
  completed: {
    label: "Completed",
    className: "bg-spr-success/15 text-spr-success",
  },
};

export function ProjectsManagerClient({
  initialProjects,
  userRole,
}: {
  initialProjects: ProjectSummary[];
  userRole: UserRole;
}) {
  const { addProjectOption } = useActiveProject();
  const [projects, setProjects] = useState<ProjectSummary[]>(initialProjects);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<"all" | ProjectStatus>("all");
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [plotAddress, setPlotAddress] = useState("");
  const [plotArea, setPlotArea] = useState("12000");
  const [totalFloors, setTotalFloors] = useState("4");
  const [status, setStatus] = useState<ProjectStatus>("under_construction");
  const [startDate, setStartDate] = useState("");
  const [targetDate, setTargetDate] = useState("");
  const [description, setDescription] = useState("");
  const [includeStilt, setIncludeStilt] = useState(true);
  const [includeGroundShops, setIncludeGroundShops] = useState(true);
  const [unitsPerFloor, setUnitsPerFloor] = useState("4");

  const isOwner = userRole === "owner";

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const created = await createProject({
        name,
        code,
        plot_address: plotAddress,
        total_plot_area_sqft: Number(plotArea),
        total_floors: Number(totalFloors),
        start_date: startDate || null,
        target_completion_date: targetDate || null,
        status,
        description: description || null,
        auto_generate_floors: true,
        include_stilt_basement: includeStilt,
        include_ground_shops: includeGroundShops,
        default_units_per_floor: Number(unitsPerFloor),
      });
      setProjects((prev) => [...prev, created]);
      addProjectOption(created);
      setName("");
      setCode("");
      setPlotAddress("");
      setDescription("");
      setShowCreateForm(false);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to create project."
      );
    } finally {
      setSaving(false);
    }
  };

  const activeCount = projects.filter(
    (p) => p.status === "under_construction"
  ).length;
  const totalFloorsSum = projects.reduce((acc, p) => acc + p.floor_count, 0);
  const normalizedQuery = searchQuery.trim().toLowerCase();
  const filteredProjects = projects.filter((p) => {
    if (statusFilter !== "all" && p.status !== statusFilter) return false;
    if (normalizedQuery) {
      const hay = `${p.name} ${p.code} ${p.plot_address}`.toLowerCase();
      if (!hay.includes(normalizedQuery)) return false;
    }
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold">
            Projects & Building Hierarchies
          </h1>
          <p className="text-sm text-spr-text-secondary">
            Multi-site Ghaziabad development portfolio and physical floor stacks.
          </p>
        </div>

        {isOwner && (
          <button
            type="button"
            onClick={() => setShowCreateForm((prev) => !prev)}
            className="inline-flex items-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse transition hover:bg-spr-accent-hover"
          >
            {showCreateForm ? (
              <X className="h-4 w-4" />
            ) : (
              <Plus className="h-4 w-4" />
            )}
            {showCreateForm ? "Close Form" : "New Project"}
          </button>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-4">
          <p className="text-xs font-medium text-spr-text-muted">
            Total Projects
          </p>
          <p className="mt-1 text-2xl font-semibold">{projects.length}</p>
        </div>
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-4">
          <p className="text-xs font-medium text-spr-text-muted">
            Under Construction
          </p>
          <p className="mt-1 text-2xl font-semibold">{activeCount}</p>
        </div>
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-4">
          <p className="text-xs font-medium text-spr-text-muted">
            Configured Floor Levels
          </p>
          <p className="mt-1 text-2xl font-semibold">{totalFloorsSum}</p>
        </div>
      </div>

      {showCreateForm && isOwner && (
        <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
          <h2 className="text-base font-semibold">Create New Project</h2>
          <p className="mt-1 text-xs text-spr-text-muted">
            Standard floor levels (Stilt/Basement, Ground Floor Shops, and
            Floors 1..N) will be auto-generated.
          </p>

          {error && (
            <div className="mt-4 flex items-center gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleCreate} className="mt-4 space-y-4">
            <div className="grid items-end gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <div className="space-y-1">
                <label className="block text-[11px] font-medium text-spr-text-secondary">
                  Project Name *
                </label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Project name (e.g. SPR Lotus Towers)"
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary placeholder:text-spr-text-muted"
                />
              </div>
              <div className="space-y-1">
                <label className="block text-[11px] font-medium text-spr-text-secondary">
                  Project Code *
                </label>
                <input
                  type="text"
                  required
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="Project code (e.g. SPR-LT)"
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm uppercase text-spr-text-primary placeholder:text-spr-text-muted"
                />
              </div>
              <div className="space-y-1">
                <label className="block text-[11px] font-medium text-spr-text-secondary">
                  Project Status
                </label>
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value as ProjectStatus)}
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary"
                >
                  <option value="planning">Planning</option>
                  <option value="under_construction">Under Construction</option>
                  <option value="completed">Completed</option>
                </select>
              </div>
              <div className="space-y-1 sm:col-span-2">
                <label className="block text-[11px] font-medium text-spr-text-secondary">
                  Plot Address *
                </label>
                <input
                  type="text"
                  required
                  value={plotAddress}
                  onChange={(e) => setPlotAddress(e.target.value)}
                  placeholder="Plot address in Ghaziabad"
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary placeholder:text-spr-text-muted"
                />
              </div>
              <div className="space-y-1">
                <label className="block text-[11px] font-medium text-spr-text-secondary">
                  Plot Area (sq.ft) *
                </label>
                <input
                  type="number"
                  required
                  min={100}
                  step="0.01"
                  value={plotArea}
                  onChange={(e) => setPlotArea(e.target.value)}
                  placeholder="Plot area (sq.ft)"
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary"
                />
              </div>
              <div className="space-y-1">
                <label className="block text-[11px] font-medium text-spr-text-secondary">
                  Upper Floors (N) *
                </label>
                <input
                  type="number"
                  required
                  min={1}
                  max={50}
                  value={totalFloors}
                  onChange={(e) => setTotalFloors(e.target.value)}
                  placeholder="Upper floors (N)"
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary"
                />
              </div>
              <div className="space-y-1">
                <label className="block text-[11px] font-medium text-spr-text-secondary">
                  Planned Units / Floor
                </label>
                <input
                  type="number"
                  min={0}
                  max={50}
                  value={unitsPerFloor}
                  onChange={(e) => setUnitsPerFloor(e.target.value)}
                  placeholder="Planned units / floor"
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary"
                />
              </div>
              <div className="space-y-1">
                <label className="block text-[11px] font-medium text-spr-text-secondary">
                  Start Date
                </label>
                <input
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary"
                />
              </div>
              <div className="space-y-1">
                <label className="block text-[11px] font-medium text-spr-text-secondary">
                  Target Completion
                </label>
                <input
                  type="date"
                  value={targetDate}
                  onChange={(e) => setTargetDate(e.target.value)}
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary"
                />
              </div>
              <div className="space-y-1 sm:col-span-2">
                <label className="block text-[11px] font-medium text-spr-text-secondary">
                  Brief Configuration Notes
                </label>
                <input
                  type="text"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Brief configuration notes (optional)"
                  className="h-10 w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary placeholder:text-spr-text-muted"
                />
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-6 text-sm text-spr-text-secondary">
              <label className="inline-flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={includeStilt}
                  onChange={(e) => setIncludeStilt(e.target.checked)}
                />
                Include Stilt / Basement
              </label>
              <label className="inline-flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={includeGroundShops}
                  onChange={(e) => setIncludeGroundShops(e.target.checked)}
                />
                Include Ground Floor Shops
              </label>
            </div>

            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-2 rounded-xl bg-spr-inverse px-5 py-2.5 text-sm font-medium text-spr-text-inverse transition hover:opacity-90 disabled:opacity-60"
            >
              {saving && <Loader2 className="h-4 w-4 animate-spin" />}
              Create Project & Generate Floors
            </button>
          </form>
        </section>
      )}

      <div className="flex flex-col gap-3 rounded-2xl border border-spr-border bg-spr-surface p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative flex-1 sm:max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-spr-text-muted" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by name, code, or plot..."
            className="w-full rounded-xl border border-spr-border bg-spr-subtle py-2 pl-9 pr-3 text-sm text-spr-text-primary placeholder:text-spr-text-muted"
          />
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {(
            [
              { value: "all", label: `All (${projects.length})` },
              { value: "under_construction", label: "Under Construction" },
              { value: "planning", label: "Planning" },
              { value: "completed", label: "Completed" },
            ] as const
          ).map((pill) => (
            <button
              key={pill.value}
              type="button"
              onClick={() => setStatusFilter(pill.value)}
              className={`rounded-xl px-3 py-1.5 text-xs font-medium transition ${
                statusFilter === pill.value
                  ? "bg-spr-inverse text-spr-text-inverse"
                  : "border border-spr-border bg-spr-subtle text-spr-text-secondary hover:text-spr-text-primary"
              }`}
            >
              {pill.label}
            </button>
          ))}
        </div>
      </div>

      {filteredProjects.length === 0 ? (
        <div className="rounded-2xl border border-spr-border bg-spr-surface p-8 text-center text-sm text-spr-text-secondary">
          {projects.length === 0
            ? "No projects configured yet."
            : "No projects match the current search or status filter."}
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {filteredProjects.map((project) => {
            const badge = STATUS_BADGE[project.status];
            return (
              <article
                key={project.id}
                className="flex flex-col justify-between rounded-2xl border border-spr-border bg-spr-surface p-5 transition hover:bg-spr-elevated"
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <span className="font-mono text-xs font-medium text-spr-text-muted">
                        {project.code}
                      </span>
                      <h2 className="text-lg font-semibold">{project.name}</h2>
                    </div>
                    <span
                      className={`rounded-full px-2.5 py-1 text-xs font-medium ${badge.className}`}
                    >
                      {badge.label}
                    </span>
                  </div>

                  <p className="flex items-start gap-2 text-sm text-spr-text-secondary">
                    <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-spr-accent" />
                    <span>{project.plot_address}</span>
                  </p>

                  {project.description && (
                    <p className="text-xs leading-relaxed text-spr-text-muted">
                      {project.description}
                    </p>
                  )}

                  <div className="grid grid-cols-3 gap-2 rounded-xl bg-spr-subtle p-3 text-xs">
                    <div>
                      <span className="text-spr-text-muted">Plot Area</span>
                      <p className="mt-0.5 font-semibold text-spr-text-primary">
                        {project.total_plot_area_sqft.toLocaleString("en-IN")}{" "}
                        sq.ft
                      </p>
                    </div>
                    <div>
                      <span className="text-spr-text-muted">Floors</span>
                      <p className="mt-0.5 flex items-center gap-1 font-semibold text-spr-text-primary">
                        <Layers className="h-3.5 w-3.5 text-spr-accent" />
                        {project.floor_count} levels
                      </p>
                    </div>
                    <div>
                      <span className="text-spr-text-muted">Target</span>
                      <p className="mt-0.5 flex items-center gap-1 font-semibold text-spr-text-primary">
                        <Calendar className="h-3.5 w-3.5 text-spr-accent" />
                        {project.target_completion_date ?? "TBD"}
                      </p>
                    </div>
                  </div>
                </div>

                <div className="mt-4 flex items-center justify-between border-t border-spr-border pt-3">
                  <span className="inline-flex items-center gap-1.5 text-xs text-spr-text-muted">
                    <Building2 className="h-3.5 w-3.5" />
                    {project.total_floors} upper residential/commercial floors
                  </span>
                  <Link
                    href={`/projects/${project.id}`}
                    className="inline-flex items-center gap-1 text-sm font-medium text-spr-text-link hover:underline"
                  >
                    Floor Hierarchy
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}

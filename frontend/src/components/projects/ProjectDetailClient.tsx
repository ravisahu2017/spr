"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowLeft,
  Building2,
  Layers,
  Loader2,
  MapPin,
  Plus,
  Trash2,
} from "lucide-react";
import {
  addBuildingFloor,
  deleteBuildingFloor,
  updateProject,
} from "@/controllers/projectController";
import {
  BuildingFloor,
  FloorType,
  ProjectDetail,
  ProjectStatus,
  UserRole,
} from "@/models/models";
import { ApiError } from "@/utils/api";

const FLOOR_TYPE_LABEL: Record<FloorType, string> = {
  stilt_basement: "Stilt / Basement",
  ground_shops: "Ground Floor Shops",
  residential_floor: "Residential / Upper Floor",
  terrace: "Terrace / Roof",
};

export function ProjectDetailClient({
  initialProject,
  userRole,
}: {
  initialProject: ProjectDetail;
  userRole: UserRole;
}) {
  const [project, setProject] = useState<ProjectDetail>(initialProject);
  const [status, setStatus] = useState<ProjectStatus>(initialProject.status);
  const [savingProject, setSavingProject] = useState(false);

  const [floorName, setFloorName] = useState("");
  const [floorType, setFloorType] = useState<FloorType>("residential_floor");
  const [floorNumber, setFloorNumber] = useState(
    String(initialProject.total_floors + 1)
  );
  const [sortOrder, setSortOrder] = useState(
    String(initialProject.floors.length)
  );
  const [unitsPlanned, setUnitsPlanned] = useState("4");
  const [notes, setNotes] = useState("");
  const [addingFloor, setAddingFloor] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isOwner = userRole === "owner";

  // Display top-down (highest floor first, stilt/basement at the bottom)
  const topDownFloors: BuildingFloor[] = [...project.floors].sort(
    (a, b) => b.sort_order - a.sort_order
  );

  const handleStatusSave = async () => {
    setSavingProject(true);
    setError(null);
    try {
      const updated = await updateProject(project.id, { status });
      setProject(updated);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to update project."
      );
    } finally {
      setSavingProject(false);
    }
  };

  const handleAddFloor = async (e: React.FormEvent) => {
    e.preventDefault();
    setAddingFloor(true);
    setError(null);
    try {
      const created = await addBuildingFloor(project.id, {
        name: floorName,
        floor_type: floorType,
        floor_number: Number(floorNumber),
        sort_order: Number(sortOrder),
        total_units_planned: Number(unitsPlanned),
        notes: notes || null,
      });
      setProject((prev) => ({
        ...prev,
        floors: [...prev.floors, created],
        floor_count: prev.floor_count + 1,
      }));
      setFloorName("");
      setNotes("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to add floor.");
    } finally {
      setAddingFloor(false);
    }
  };

  const handleDeleteFloor = async (floorId: number) => {
    setError(null);
    try {
      await deleteBuildingFloor(project.id, floorId);
      setProject((prev) => ({
        ...prev,
        floors: prev.floors.filter((f) => f.id !== floorId),
        floor_count: prev.floor_count - 1,
      }));
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to remove floor."
      );
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4">
        <Link
          href="/projects"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-spr-text-link hover:underline"
        >
          <ArrowLeft className="h-4 w-4" />
          All Projects
        </Link>
        <span className="font-mono text-xs text-spr-text-muted">
          {project.code}
        </span>
      </div>

      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <h1 className="text-2xl font-semibold">{project.name}</h1>
            <p className="flex items-center gap-2 text-sm text-spr-text-secondary">
              <MapPin className="h-4 w-4 text-spr-accent" />
              {project.plot_address}
            </p>
            {project.description && (
              <p className="max-w-2xl text-sm text-spr-text-muted">
                {project.description}
              </p>
            )}
          </div>

          {isOwner && (
            <div className="flex items-center gap-2">
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value as ProjectStatus)}
                className="rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
              >
                <option value="planning">Planning</option>
                <option value="under_construction">Under Construction</option>
                <option value="completed">Completed</option>
              </select>
              <button
                type="button"
                disabled={savingProject}
                onClick={() => void handleStatusSave()}
                className="rounded-xl bg-spr-accent px-4 py-2 text-sm font-medium text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
              >
                {savingProject ? "Saving..." : "Update Status"}
              </button>
            </div>
          )}
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-4">
          <div className="rounded-xl bg-spr-subtle p-3 text-xs">
            <span className="text-spr-text-muted">Total Plot Area</span>
            <p className="mt-1 text-sm font-semibold">
              {project.total_plot_area_sqft.toLocaleString("en-IN")} sq.ft
            </p>
          </div>
          <div className="rounded-xl bg-spr-subtle p-3 text-xs">
            <span className="text-spr-text-muted">Floor Levels</span>
            <p className="mt-1 text-sm font-semibold">
              {project.floors.length} levels
            </p>
          </div>
          <div className="rounded-xl bg-spr-subtle p-3 text-xs">
            <span className="text-spr-text-muted">Start Date</span>
            <p className="mt-1 text-sm font-semibold">
              {project.start_date ?? "Not set"}
            </p>
          </div>
          <div className="rounded-xl bg-spr-subtle p-3 text-xs">
            <span className="text-spr-text-muted">Target Completion</span>
            <p className="mt-1 text-sm font-semibold">
              {project.target_completion_date ?? "Not set"}
            </p>
          </div>
        </div>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <div className="mb-4 flex items-center gap-2">
          <Layers className="h-5 w-5 text-spr-accent" />
          <h2 className="text-base font-semibold">
            Physical Building & Floor Hierarchy (Top-Down)
          </h2>
        </div>

        <div className="space-y-2.5">
          {topDownFloors.map((floor) => (
            <div
              key={floor.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-spr-border bg-spr-subtle px-4 py-3"
            >
              <div className="flex items-center gap-3">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-spr-inverse font-mono text-xs font-semibold text-spr-text-inverse">
                  {floor.floor_number < 0 ? "B/S" : `F${floor.floor_number}`}
                </div>
                <div>
                  <p className="text-sm font-semibold">{floor.name}</p>
                  <p className="text-xs text-spr-text-muted">
                    {FLOOR_TYPE_LABEL[floor.floor_type]}
                    {floor.notes ? ` · ${floor.notes}` : ""}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-4">
                <span className="inline-flex items-center gap-1 rounded-full bg-spr-surface px-3 py-1 text-xs font-medium text-spr-text-secondary">
                  <Building2 className="h-3.5 w-3.5 text-spr-accent" />
                  {floor.total_units_planned} units planned
                </span>
                {isOwner && (
                  <button
                    type="button"
                    aria-label={`Remove ${floor.name}`}
                    onClick={() => void handleDeleteFloor(floor.id)}
                    className="rounded-lg border border-spr-border bg-spr-surface p-1.5 text-spr-text-muted hover:text-spr-error"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>

        {isOwner && (
          <form
            onSubmit={handleAddFloor}
            className="mt-6 grid items-end gap-3 border-t border-spr-border pt-5 sm:grid-cols-2 lg:grid-cols-6"
          >
            <div className="space-y-1 lg:col-span-2">
              <label className="block text-[11px] font-medium text-spr-text-secondary">
                Level Name *
              </label>
              <input
                type="text"
                required
                value={floorName}
                onChange={(e) => setFloorName(e.target.value)}
                placeholder="Level name (e.g. Terrace)"
                className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary placeholder:text-spr-text-muted"
              />
            </div>
            <div className="space-y-1">
              <label className="block text-[11px] font-medium text-spr-text-secondary">
                Floor Type
              </label>
              <select
                value={floorType}
                onChange={(e) => setFloorType(e.target.value as FloorType)}
                className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
              >
                <option value="residential_floor">Residential Floor</option>
                <option value="ground_shops">Ground Floor Shops</option>
                <option value="stilt_basement">Stilt / Basement</option>
                <option value="terrace">Terrace</option>
              </select>
            </div>
            <div className="space-y-1">
              <label className="block text-[11px] font-medium text-spr-text-secondary">
                Floor # *
              </label>
              <input
                type="number"
                required
                value={floorNumber}
                onChange={(e) => setFloorNumber(e.target.value)}
                placeholder="Floor #"
                className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
              />
            </div>
            <div className="space-y-1">
              <label className="block text-[11px] font-medium text-spr-text-secondary">
                Display Order *
              </label>
              <input
                type="number"
                required
                value={sortOrder}
                onChange={(e) => setSortOrder(e.target.value)}
                placeholder="Order"
                className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
              />
            </div>
            <div className="space-y-1">
              <label className="block text-[11px] font-medium text-spr-text-secondary">
                Planned Units
              </label>
              <div className="flex gap-2">
                <input
                  type="number"
                  min={0}
                  value={unitsPlanned}
                  onChange={(e) => setUnitsPlanned(e.target.value)}
                  placeholder="Units"
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm"
                />
                <button
                  type="submit"
                  disabled={addingFloor}
                  className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-spr-accent px-4 py-2 text-sm font-medium text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
                >
                  {addingFloor ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Plus className="h-4 w-4" />
                  )}
                  Add
                </button>
              </div>
            </div>
          </form>
        )}
      </section>
    </div>
  );
}

"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Building2,
  Check,
  ChevronDown,
  Layers,
  MapPin,
  Search,
} from "lucide-react";
import { ProjectStatus, ProjectSummary } from "@/models/models";

const STATUS_META: Record<
  ProjectStatus,
  { label: string; badgeClass: string }
> = {
  planning: {
    label: "Planning",
    badgeClass: "bg-spr-info/15 text-spr-info",
  },
  under_construction: {
    label: "Active",
    badgeClass: "bg-spr-warning/15 text-spr-warning",
  },
  completed: {
    label: "Completed",
    badgeClass: "bg-spr-success/15 text-spr-success",
  },
};

interface ProjectSelectorProps {
  projects: ProjectSummary[];
  selectedProjectId: number;
  onSelect: (projectId: number) => void;
  disabled?: boolean;
}

export function ProjectSelector({
  projects,
  selectedProjectId,
  onSelect,
  disabled = false,
}: ProjectSelectorProps) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<"all" | ProjectStatus>(
    "all"
  );
  const containerRef = useRef<HTMLDivElement | null>(null);

  const selectedProject =
    projects.find((p) => p.id === selectedProjectId) ?? projects[0];

  useEffect(() => {
    if (!open) return;

    const handleClickOutside = (event: MouseEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(event.target as Node)
      ) {
        setOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };

    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  const filteredProjects = useMemo(() => {
    const q = query.trim().toLowerCase();
    return projects.filter((p) => {
      if (statusFilter !== "all" && p.status !== statusFilter) return false;
      if (!q) return true;
      return (
        p.name.toLowerCase().includes(q) ||
        p.code.toLowerCase().includes(q) ||
        p.plot_address.toLowerCase().includes(q)
      );
    });
  }, [projects, query, statusFilter]);

  if (!selectedProject) return null;

  const selectedStatus = STATUS_META[selectedProject.status];

  return (
    <div ref={containerRef} className="relative w-full sm:w-auto sm:min-w-[340px]">
      <button
        type="button"
        disabled={disabled}
        aria-expanded={open}
        aria-haspopup="listbox"
        onClick={() => setOpen((prev) => !prev)}
        className="flex w-full items-center justify-between gap-3 rounded-2xl border border-spr-border bg-spr-surface px-4 py-2.5 text-left transition hover:bg-spr-elevated disabled:opacity-60"
      >
        <div className="flex min-w-0 items-center gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-spr-inverse text-spr-text-inverse">
            <Building2 className="h-4 w-4 text-spr-accent" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-mono text-[11px] font-semibold text-spr-text-muted">
                {selectedProject.code}
              </span>
              <span
                className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${selectedStatus.badgeClass}`}
              >
                {selectedStatus.label}
              </span>
            </div>
            <p className="truncate text-sm font-semibold text-spr-text-primary">
              {selectedProject.name}
            </p>
          </div>
        </div>
        <ChevronDown
          className={`h-4 w-4 shrink-0 text-spr-text-muted transition-transform ${
            open ? "rotate-180" : ""
          }`}
        />
      </button>

      {open && (
        <div
          role="listbox"
          className="absolute right-0 z-40 mt-2 w-full min-w-[300px] overflow-hidden rounded-2xl border border-spr-border bg-spr-elevated shadow-[var(--theme-shadow-medium)] sm:w-[420px]"
        >
          <div className="space-y-2.5 border-b border-spr-border p-3">
            <div className="relative">
              <Search className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-spr-text-muted" />
              <input
                type="text"
                autoFocus
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search project name, code, or area..."
                className="w-full rounded-xl border border-spr-border bg-spr-subtle py-2 pr-3 pl-8 text-xs text-spr-text-primary placeholder:text-spr-text-muted focus:border-spr-accent focus:outline-none"
              />
            </div>

            <div className="flex flex-wrap gap-1.5">
              {(
                [
                  { id: "all", label: "All" },
                  { id: "under_construction", label: "Active" },
                  { id: "planning", label: "Planning" },
                  { id: "completed", label: "Completed" },
                ] as const
              ).map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setStatusFilter(tab.id)}
                  className={`rounded-lg px-2.5 py-1 text-[11px] font-medium transition ${
                    statusFilter === tab.id
                      ? "bg-spr-inverse text-spr-text-inverse"
                      : "bg-spr-subtle text-spr-text-secondary hover:text-spr-text-primary"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          <div className="max-h-72 overflow-y-auto p-1.5">
            {filteredProjects.length === 0 ? (
              <p className="px-3 py-6 text-center text-xs text-spr-text-muted">
                No matching projects found.
              </p>
            ) : (
              filteredProjects.map((project) => {
                const isSelected = project.id === selectedProject.id;
                const badge = STATUS_META[project.status];
                return (
                  <button
                    key={project.id}
                    type="button"
                    role="option"
                    aria-selected={isSelected}
                    onClick={() => {
                      setOpen(false);
                      if (!isSelected) {
                        onSelect(project.id);
                      }
                    }}
                    className={`flex w-full items-start justify-between gap-3 rounded-xl px-3 py-2.5 text-left transition ${
                      isSelected
                        ? "bg-spr-subtle"
                        : "hover:bg-spr-subtle/70"
                    }`}
                  >
                    <div className="min-w-0 space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-[11px] font-semibold text-spr-text-muted">
                          {project.code}
                        </span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${badge.badgeClass}`}
                        >
                          {badge.label}
                        </span>
                      </div>
                      <p className="truncate text-sm font-semibold text-spr-text-primary">
                        {project.name}
                      </p>
                      <div className="flex items-center gap-3 text-[11px] text-spr-text-muted">
                        <span className="flex min-w-0 items-center gap-1 truncate">
                          <MapPin className="h-3 w-3 shrink-0 text-spr-accent" />
                          <span className="truncate">{project.plot_address}</span>
                        </span>
                        <span className="flex shrink-0 items-center gap-1">
                          <Layers className="h-3 w-3 text-spr-accent" />
                          {project.floor_count}
                        </span>
                      </div>
                    </div>

                    {isSelected && (
                      <Check className="mt-1 h-4 w-4 shrink-0 text-spr-accent" />
                    )}
                  </button>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
}

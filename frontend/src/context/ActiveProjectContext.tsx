"use client";

import React, {
  createContext,
  Suspense,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { ProjectSummary } from "@/models/models";

const ACTIVE_PROJECT_COOKIE = "active_project_id";

interface ActiveProjectContextValue {
  projects: ProjectSummary[];
  activeProjectId: number;
  activeProject: ProjectSummary | null;
  setActiveProjectId: (projectId: number) => void;
  addProjectOption: (project: ProjectSummary) => void;
}

const ActiveProjectContext = createContext<ActiveProjectContextValue>({
  projects: [],
  activeProjectId: 0,
  activeProject: null,
  setActiveProjectId: () => {},
  addProjectOption: () => {},
});

function persistProjectCookie(projectId: number) {
  if (typeof document === "undefined" || projectId <= 0) return;
  document.cookie = `${ACTIVE_PROJECT_COOKIE}=${projectId}; path=/; max-age=2592000; SameSite=Lax`;
}

function SearchParamProjectSync({
  projects,
  onSyncFromQuery,
}: {
  projects: ProjectSummary[];
  onSyncFromQuery: (projectId: number) => void;
}) {
  const searchParams = useSearchParams();
  const queryIdStr = searchParams.get("projectId");

  useEffect(() => {
    const qId = Number(queryIdStr);
    if (Number.isInteger(qId) && qId > 0 && projects.some((p) => p.id === qId)) {
      persistProjectCookie(qId);
      onSyncFromQuery(qId);
    }
  }, [queryIdStr, projects, onSyncFromQuery]);

  return null;
}

export function ActiveProjectProvider({
  initialProjects,
  initialActiveProjectId,
  children,
}: {
  initialProjects: ProjectSummary[];
  initialActiveProjectId: number;
  children: React.ReactNode;
}) {
  const router = useRouter();
  const pathname = usePathname();
  const [addedProjects, setAddedProjects] = useState<ProjectSummary[]>([]);
  const [activeProjectId, setActiveProjectIdState] = useState<number>(
    initialActiveProjectId || initialProjects[0]?.id || 0
  );

  const projects = useMemo(() => {
    if (addedProjects.length === 0) return initialProjects;
    const seen = new Set(initialProjects.map((p) => p.id));
    return [...initialProjects, ...addedProjects.filter((p) => !seen.has(p.id))];
  }, [initialProjects, addedProjects]);

  useEffect(() => {
    if (initialActiveProjectId > 0) {
      persistProjectCookie(initialActiveProjectId);
    }
  }, [initialActiveProjectId]);

  const syncFromQuery = useCallback((projectId: number) => {
    setActiveProjectIdState((prev) => (prev === projectId ? prev : projectId));
  }, []);

  const setActiveProjectId = useCallback(
    (projectId: number) => {
      if (!projects.some((p) => p.id === projectId)) return;
      persistProjectCookie(projectId);
      setActiveProjectIdState(projectId);
      if (
        typeof window !== "undefined" &&
        new URLSearchParams(window.location.search).has("projectId")
      ) {
        router.replace(`${pathname}?projectId=${projectId}`, { scroll: false });
      }
    },
    [projects, router, pathname]
  );

  const addProjectOption = useCallback((project: ProjectSummary) => {
    setAddedProjects((prev) =>
      prev.some((p) => p.id === project.id) ? prev : [...prev, project]
    );
  }, []);

  const activeProject =
    projects.find((p) => p.id === activeProjectId) ?? projects[0] ?? null;

  return (
    <ActiveProjectContext.Provider
      value={{
        projects,
        activeProjectId: activeProject?.id ?? 0,
        activeProject,
        setActiveProjectId,
        addProjectOption,
      }}
    >
      <Suspense fallback={null}>
        <SearchParamProjectSync
          projects={projects}
          onSyncFromQuery={syncFromQuery}
        />
      </Suspense>
      {children}
    </ActiveProjectContext.Provider>
  );
}

export function useActiveProject(): ActiveProjectContextValue {
  return useContext(ActiveProjectContext);
}

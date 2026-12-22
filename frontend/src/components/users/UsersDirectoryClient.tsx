"use client";

import React, { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  FolderKanban,
  Loader2,
  Pencil,
  Plus,
  Send,
  ShieldCheck,
  UserCheck,
  UserX,
  X,
} from "lucide-react";
import {
  SendNotificationModal,
  SendNotificationPreset,
} from "@/components/notifications/SendNotificationModal";
import {
  createStaffUser,
  updateStaffUser,
} from "@/controllers/authController";
import {
  ProjectSummary,
  StaffUser,
  UpdateUserPayload,
  UserRole,
} from "@/models/models";
import { ApiError } from "@/utils/api";
import {
  sanitizeIndianMobileInput,
  validateIndianMobile,
  validateOptionalEmail,
  validateRequiredText,
} from "@/utils/validators";

const ROLE_OPTIONS: Array<{ value: UserRole; label: string; hint: string }> = [
  {
    value: "owner",
    label: "Owner / Super Admin",
    hint: "Full access to all projects, profit numbers, Staff & Roles, Settings & Lists, and Message Rules.",
  },
  {
    value: "project_owner",
    label: "Project Owner",
    hint: "Full work & approval powers only on assigned projects. Company settings stay with Owner.",
  },
  {
    value: "site_engineer",
    label: "Site Engineer",
    hint: "Only Daily Site Work, Gate Entries & Daily Material Used; buyer prices & payments stay hidden.",
  },
  {
    value: "accounts_sales",
    label: "Accounts & Sales Team",
    hint: "Orders, Contractor & Supplier bills, Flats & Shops, Buyer Payments & Legal Documents.",
  },
];

export function UsersDirectoryClient({
  initialUsers,
  currentUserId,
  projects = [],
}: {
  initialUsers: StaffUser[];
  currentUserId: number;
  projects?: ProjectSummary[];
}) {
  const [users, setUsers] = useState<StaffUser[]>(initialUsers);
  const [error, setError] = useState<string | null>(null);

  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<UserRole>("site_engineer");
  const [assignedProjectIds, setAssignedProjectIds] = useState<number[]>([]);
  const [password, setPassword] = useState("");
  const [saving, setSaving] = useState(false);
  const [editingProjectsUserId, setEditingProjectsUserId] = useState<
    number | null
  >(null);
  const [draftProjectIds, setDraftProjectIds] = useState<number[]>([]);
  const [savingProjects, setSavingProjects] = useState(false);
  const [notifyPreset, setNotifyPreset] =
    useState<SendNotificationPreset | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Edit Access modal state
  const [editingUser, setEditingUser] = useState<StaffUser | null>(null);
  const [editFullName, setEditFullName] = useState("");
  const [editEmail, setEditEmail] = useState("");
  const [editRole, setEditRole] = useState<UserRole>("site_engineer");
  const [editProjectIds, setEditProjectIds] = useState<number[]>([]);
  const [editIsActive, setEditIsActive] = useState(true);
  const [editPassword, setEditPassword] = useState("");
  const [editError, setEditError] = useState<string | null>(null);
  const [savingEdit, setSavingEdit] = useState(false);

  const openEditModal = (target: StaffUser) => {
    setEditingUser(target);
    setEditFullName(target.full_name);
    setEditEmail(target.email ?? "");
    setEditRole(target.role);
    setEditProjectIds(target.assigned_project_ids ?? []);
    setEditIsActive(target.is_active);
    setEditPassword("");
    setEditError(null);
  };

  const toggleEditProject = (projectId: number) => {
    setEditProjectIds((prev) =>
      prev.includes(projectId)
        ? prev.filter((id) => id !== projectId)
        : [...prev, projectId]
    );
  };

  const handleSaveEditAccess = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingUser) return;
    const nameCheck = validateRequiredText(editFullName, "Full name", 2);
    if (nameCheck.error) {
      setEditError(nameCheck.error);
      return;
    }
    const emailCheck = validateOptionalEmail(editEmail, "Email");
    if (emailCheck.error) {
      setEditError(emailCheck.error);
      return;
    }
    if (editPassword.trim() && editPassword.trim().length < 6) {
      setEditError("New password must be at least 6 characters.");
      return;
    }
    const isScoped =
      editRole === "project_owner" || editRole === "site_engineer";
    if (editRole === "project_owner" && editProjectIds.length === 0) {
      setEditError(
        "Assign at least one project when setting role to Project Owner."
      );
      return;
    }
    setSavingEdit(true);
    setEditError(null);
    setSuccessMsg(null);
    try {
      const payload: UpdateUserPayload = {
        full_name: nameCheck.value,
        email: emailCheck.value,
        assigned_project_ids: isScoped ? editProjectIds : [],
      };
      if (editingUser.id !== currentUserId) {
        payload.role = editRole;
        payload.is_active = editIsActive;
      }
      if (editPassword.trim()) {
        payload.password = editPassword.trim();
      }
      const updated = await updateStaffUser(editingUser.id, payload);
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
      setSuccessMsg(`Updated access for ${updated.full_name}.`);
      setEditingUser(null);
    } catch (err) {
      setEditError(
        err instanceof ApiError ? err.message : "Unable to update user access."
      );
    } finally {
      setSavingEdit(false);
    }
  };

  const isProjectScopedRole =
    role === "project_owner" || role === "site_engineer";

  const toggleCreateProject = (projectId: number) => {
    setAssignedProjectIds((prev) =>
      prev.includes(projectId)
        ? prev.filter((id) => id !== projectId)
        : [...prev, projectId]
    );
  };

  const toggleDraftProject = (projectId: number) => {
    setDraftProjectIds((prev) =>
      prev.includes(projectId)
        ? prev.filter((id) => id !== projectId)
        : [...prev, projectId]
    );
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const nameCheck = validateRequiredText(fullName, "Full name", 2);
    if (nameCheck.error) {
      setError(nameCheck.error);
      return;
    }
    const phoneCheck = validateIndianMobile(phone, "Mobile number");
    if (phoneCheck.error) {
      setError(phoneCheck.error);
      return;
    }
    const emailCheck = validateOptionalEmail(email, "Email");
    if (emailCheck.error) {
      setError(emailCheck.error);
      return;
    }
    if (password.trim().length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }
    if (role === "project_owner" && assignedProjectIds.length === 0) {
      setError("Assign at least one project for a Project Owner account.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const created = await createStaffUser({
        full_name: nameCheck.value,
        phone: phoneCheck.value,
        email: emailCheck.value,
        role,
        password: password.trim(),
        assigned_project_ids: isProjectScopedRole ? assignedProjectIds : [],
      });
      setUsers((prev) => [...prev, created]);
      setFullName("");
      setPhone("");
      setEmail("");
      setPassword("");
      setAssignedProjectIds([]);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to add user.");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveUserProjects = async (target: StaffUser) => {
    if (target.role === "project_owner" && draftProjectIds.length === 0) {
      setError("A Project Owner must have at least one assigned project.");
      return;
    }
    setSavingProjects(true);
    setError(null);
    try {
      const updated = await updateStaffUser(target.id, {
        assigned_project_ids: draftProjectIds,
      });
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
      setEditingProjectsUserId(null);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to update assigned projects."
      );
    } finally {
      setSavingProjects(false);
    }
  };

  const handleToggleActive = async (target: StaffUser) => {
    setError(null);
    try {
      const updated = await updateStaffUser(target.id, {
        is_active: !target.is_active,
      });
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Unable to update user status."
      );
    }
  };

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <h2 className="text-base font-semibold">Add Staff Member</h2>
        <p className="mt-1 text-xs text-spr-text-muted">
          Create role-scoped accounts for Project Owners, Site Engineers, and
          Accounts & Sales staff. Project Owners get full operational & approval
          rights strictly on their assigned projects while company settings stay
          with Owner.
        </p>

        {error && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form
          onSubmit={handleCreate}
          className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-6"
        >
          <input
            type="text"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Full name"
            className="rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary placeholder:text-spr-text-muted"
          />
          <input
            type="tel"
            inputMode="numeric"
            maxLength={14}
            required
            value={phone}
            onChange={(e) => setPhone(sanitizeIndianMobileInput(e.target.value))}
            placeholder="10-digit mobile"
            className="rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary placeholder:text-spr-text-muted"
          />
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Email (optional)"
            className="rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary placeholder:text-spr-text-muted"
          />
          <select
            value={role}
            onChange={(e) => setRole(e.target.value as UserRole)}
            className="rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary"
          >
            {ROLE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
          <div className="flex gap-2 lg:col-span-2">
            <input
              type="password"
              required
              minLength={6}
              aria-label="Initial password (6+ characters)"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Password (6+ chars)"
              className="min-w-[140px] flex-1 rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-sm text-spr-text-primary placeholder:text-spr-text-muted"
            />
            <button
              type="submit"
              disabled={saving}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-xl bg-spr-accent px-4 py-2 text-sm font-medium text-spr-text-inverse transition hover:bg-spr-accent-hover disabled:opacity-60"
            >
              {saving ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Plus className="h-4 w-4" />
              )}
              Add
            </button>
          </div>
          {isProjectScopedRole && (
            <div className="rounded-xl border border-spr-border bg-spr-subtle p-3 sm:col-span-2 lg:col-span-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-semibold text-spr-text-primary">
                  Assigned Projects{" "}
                  {role === "project_owner" ? (
                    <span className="text-spr-error">(Required)</span>
                  ) : (
                    <span className="font-normal text-spr-text-muted">
                      (Optional — leave empty to allow site access across active projects)
                    </span>
                  )}
                </span>
                <span className="text-[11px] text-spr-text-muted">
                  {assignedProjectIds.length} selected
                </span>
              </div>
              {projects.length === 0 ? (
                <p className="mt-1.5 text-xs text-spr-text-muted">
                  No projects created yet. Create a project first before assigning Project Owners.
                </p>
              ) : (
                <div className="mt-2 flex flex-wrap gap-2">
                  {projects.map((proj) => {
                    const checked = assignedProjectIds.includes(proj.id);
                    return (
                      <label
                        key={proj.id}
                        className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs transition ${
                          checked
                            ? "border-spr-accent bg-spr-accent/10 font-medium text-spr-text-primary"
                            : "border-spr-border bg-spr-surface text-spr-text-secondary hover:bg-spr-elevated"
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleCreateProject(proj.id)}
                          className="accent-spr-accent"
                        />
                        <span>{proj.name}</span>
                        <span className="font-mono text-[10px] text-spr-text-muted">
                          {proj.code}
                        </span>
                      </label>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </form>
      </section>

      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <h2 className="mb-4 text-base font-semibold">Staff Directory</h2>
        {successMsg && (
          <div className="mb-4 flex items-center gap-2 rounded-xl border border-spr-success/30 bg-spr-success/10 p-3 text-sm text-spr-success">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{successMsg}</span>
          </div>
        )}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-spr-border text-xs uppercase text-spr-text-muted">
                <th className="py-2.5 pr-4">Name</th>
                <th className="py-2.5 pr-4">Mobile</th>
                <th className="py-2.5 pr-4">Role</th>
                <th className="py-2.5 pr-4">Assigned Projects</th>
                <th className="py-2.5 pr-4">Status</th>
                <th className="py-2.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-spr-border">
              {users.map((u) => {
                const canScopeProjects =
                  u.role === "project_owner" || u.role === "site_engineer";
                const isEditingProjects = editingProjectsUserId === u.id;
                const assignedProjects = projects.filter((p) =>
                  (u.assigned_project_ids ?? []).includes(p.id)
                );

                return (
                <tr key={u.id}>
                  <td className="py-3 pr-4 font-medium">{u.full_name}</td>
                  <td className="py-3 pr-4 font-mono text-xs">{u.phone}</td>
                  <td className="py-3 pr-4">
                    <span className="rounded-full bg-spr-subtle px-2.5 py-1 text-xs font-medium">
                      {ROLE_OPTIONS.find((r) => r.value === u.role)?.label ??
                        u.role}
                    </span>
                  </td>
                  <td className="py-3 pr-4">
                    {!canScopeProjects ? (
                      <span className="text-xs text-spr-text-muted">
                        All Projects
                      </span>
                    ) : isEditingProjects ? (
                      <div className="space-y-2 rounded-xl border border-spr-border bg-spr-subtle p-2.5">
                        <div className="flex flex-wrap gap-1.5">
                          {projects.map((proj) => {
                            const checked = draftProjectIds.includes(proj.id);
                            return (
                              <label
                                key={proj.id}
                                className={`inline-flex cursor-pointer items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] ${
                                  checked
                                    ? "border-spr-accent bg-spr-accent/10 font-medium text-spr-text-primary"
                                    : "border-spr-border bg-spr-surface text-spr-text-secondary"
                                }`}
                              >
                                <input
                                  type="checkbox"
                                  checked={checked}
                                  onChange={() => toggleDraftProject(proj.id)}
                                  className="accent-spr-accent"
                                />
                                <span>{proj.code}</span>
                              </label>
                            );
                          })}
                        </div>
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            disabled={savingProjects}
                            onClick={() => void handleSaveUserProjects(u)}
                            className="rounded-md bg-spr-accent px-2.5 py-1 text-[11px] font-medium text-spr-text-inverse disabled:opacity-60"
                          >
                            {savingProjects ? "Saving..." : "Save"}
                          </button>
                          <button
                            type="button"
                            onClick={() => setEditingProjectsUserId(null)}
                            className="rounded-md border border-spr-border bg-spr-surface px-2.5 py-1 text-[11px] text-spr-text-secondary"
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    ) : (
                      <div className="flex flex-wrap items-center gap-1.5">
                        {assignedProjects.length > 0 ? (
                          assignedProjects.map((proj) => (
                            <span
                              key={proj.id}
                              className="rounded-md border border-spr-border bg-spr-subtle px-2 py-0.5 font-mono text-[11px] text-spr-text-primary"
                            >
                              {proj.code}
                            </span>
                          ))
                        ) : u.role === "project_owner" ? (
                          <span className="rounded-md bg-spr-warning/15 px-2 py-0.5 text-[11px] font-medium text-spr-warning">
                            Unassigned (defaults to Owner)
                          </span>
                        ) : (
                          <span className="text-xs text-spr-text-muted">
                            All Assigned / Open
                          </span>
                        )}
                      </div>
                    )}
                  </td>
                  <td className="py-3 pr-4">
                    <span
                      className={`inline-flex items-center gap-1 text-xs font-medium ${
                        u.is_active ? "text-spr-success" : "text-spr-error"
                      }`}
                    >
                      {u.is_active ? (
                        <UserCheck className="h-3.5 w-3.5" />
                      ) : (
                        <UserX className="h-3.5 w-3.5" />
                      )}
                      {u.is_active ? "Active" : "Inactive"}
                    </span>
                  </td>
                  <td className="py-3 text-right">
                    <div className="inline-flex flex-wrap items-center justify-end gap-1.5">
                      <button
                        type="button"
                        onClick={() => openEditModal(u)}
                        className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                      >
                        <Pencil className="h-3 w-3 text-spr-accent" />
                        Edit Access
                      </button>
                      {canScopeProjects && !isEditingProjects && (
                        <button
                          type="button"
                          onClick={() => {
                            setEditingProjectsUserId(u.id);
                            setDraftProjectIds(u.assigned_project_ids ?? []);
                          }}
                          className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                        >
                          <FolderKanban className="h-3 w-3 text-spr-accent" />
                          Projects
                        </button>
                      )}
                      {u.is_active && (
                        <button
                          type="button"
                          onClick={() =>
                            setNotifyPreset({
                              title: `Send Portal Access (${u.full_name})`,
                              eventKey: "staff_created",
                              defaultMode: "user_whatsapp",
                              recipientName: u.full_name,
                              recipientPhone: u.phone,
                              recipientRole: u.role,
                              referenceType: "user",
                              referenceId: u.id,
                              initialMessage: `Welcome to SPR Infra Homes ERP, ${u.full_name}! Your ${ROLE_OPTIONS.find((r) => r.value === u.role)?.label ?? u.role} account is active. Sign in with mobile ${u.phone} at ${typeof window !== "undefined" ? window.location.origin : "the portal"}.`,
                            })
                          }
                          className="inline-flex items-center gap-1 rounded-lg border border-spr-border bg-spr-subtle px-2.5 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                        >
                          <Send className="h-3 w-3 text-spr-accent" />
                          Welcome
                        </button>
                      )}
                      {u.id !== currentUserId && (
                        <button
                          type="button"
                          onClick={() => void handleToggleActive(u)}
                          className="rounded-lg border border-spr-border bg-spr-subtle px-3 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                        >
                          {u.is_active ? "Deactivate" : "Activate"}
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
      {editingUser ? (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="edit-user-access-modal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-spr-inverse/60 p-4"
        >
          <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl border border-spr-border bg-spr-surface p-5 shadow-xl">
            <div className="mb-4 flex items-start justify-between gap-2">
              <div>
                <h3
                  id="edit-user-access-modal-title"
                  className="inline-flex items-center gap-1.5 text-base font-semibold text-spr-text-primary"
                >
                  <ShieldCheck className="h-4 w-4 text-spr-accent" />
                  Edit Access — {editingUser.full_name}
                </h3>
                <p className="mt-0.5 font-mono text-xs text-spr-text-muted">
                  Mobile: {editingUser.phone}
                </p>
              </div>
              <button
                type="button"
                aria-label="Close modal"
                onClick={() => setEditingUser(null)}
                className="rounded-lg border border-spr-border bg-spr-subtle p-1 text-spr-text-secondary hover:text-spr-text-primary"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <p className="mb-3 rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-[11px] text-spr-text-secondary">
              Changing Role, Assigned Projects, Active status, or Password signs
              out existing sessions for this staff member immediately.
            </p>

            {editError ? (
              <div className="mb-3 flex items-start gap-2 rounded-xl border border-spr-error/40 bg-spr-error/10 p-3 text-xs text-spr-error">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{editError}</span>
              </div>
            ) : null}

            <form onSubmit={handleSaveEditAccess} className="space-y-3.5">
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                    Full Name *
                  </label>
                  <input
                    type="text"
                    required
                    minLength={2}
                    value={editFullName}
                    onChange={(e) => setEditFullName(e.target.value)}
                    className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                    Email (Optional)
                  </label>
                  <input
                    type="email"
                    value={editEmail}
                    onChange={(e) => setEditEmail(e.target.value)}
                    placeholder="name@sprinfra.com"
                    className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                  Access Role *
                </label>
                <select
                  disabled={editingUser.id === currentUserId}
                  value={editRole}
                  onChange={(e) => setEditRole(e.target.value as UserRole)}
                  className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary disabled:opacity-60"
                >
                  {ROLE_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
                <p className="mt-1 text-[11px] text-spr-text-muted">
                  {editingUser.id === currentUserId
                    ? "Your own Owner role cannot be changed here (self-lockout guard)."
                    : ROLE_OPTIONS.find((opt) => opt.value === editRole)?.hint}
                </p>
              </div>

              {(editRole === "project_owner" ||
                editRole === "site_engineer") && (
                <div className="rounded-xl border border-spr-border bg-spr-subtle p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-spr-text-primary">
                      Assigned Projects{" "}
                      {editRole === "project_owner" ? (
                        <span className="text-spr-error">(Required)</span>
                      ) : (
                        <span className="font-normal text-spr-text-muted">
                          (Optional — empty = open site access)
                        </span>
                      )}
                    </span>
                    <span className="text-[11px] text-spr-text-muted">
                      {editProjectIds.length} selected
                    </span>
                  </div>
                  {projects.length === 0 ? (
                    <p className="mt-1.5 text-xs text-spr-text-muted">
                      No projects available yet.
                    </p>
                  ) : (
                    <div className="mt-2 flex flex-wrap gap-2">
                      {projects.map((proj) => {
                        const checked = editProjectIds.includes(proj.id);
                        return (
                          <label
                            key={proj.id}
                            className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs transition ${
                              checked
                                ? "border-spr-accent bg-spr-accent/10 font-medium text-spr-text-primary"
                                : "border-spr-border bg-spr-surface text-spr-text-secondary hover:bg-spr-elevated"
                            }`}
                          >
                            <input
                              type="checkbox"
                              checked={checked}
                              onChange={() => toggleEditProject(proj.id)}
                              className="accent-spr-accent"
                            />
                            <span>{proj.name}</span>
                            <span className="font-mono text-[10px] text-spr-text-muted">
                              {proj.code}
                            </span>
                          </label>
                        );
                      })}
                    </div>
                  )}
                </div>
              )}

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-medium text-spr-text-secondary">
                    Reset Password (Optional)
                  </label>
                  <input
                    type="password"
                    minLength={6}
                    value={editPassword}
                    onChange={(e) => setEditPassword(e.target.value)}
                    placeholder="Leave blank to keep current"
                    className="w-full rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs text-spr-text-primary"
                  />
                </div>
                <div className="flex items-end">
                  <label
                    className={`flex w-full items-center gap-2 rounded-xl border border-spr-border bg-spr-subtle px-3 py-2 text-xs font-medium ${
                      editingUser.id === currentUserId
                        ? "opacity-60"
                        : "cursor-pointer"
                    }`}
                  >
                    <input
                      type="checkbox"
                      disabled={editingUser.id === currentUserId}
                      checked={editIsActive}
                      onChange={(e) => setEditIsActive(e.target.checked)}
                      className="accent-spr-accent"
                    />
                    <span>
                      {editIsActive ? "Account Active" : "Account Inactive"}
                    </span>
                  </label>
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-1">
                <button
                  type="button"
                  onClick={() => setEditingUser(null)}
                  className="rounded-xl border border-spr-border px-3.5 py-2 text-xs font-medium text-spr-text-secondary hover:bg-spr-subtle"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingEdit}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-spr-accent px-4 py-2 text-xs font-semibold text-spr-text-inverse hover:bg-spr-accent-hover disabled:opacity-60"
                >
                  {savingEdit && (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  )}
                  Save Access Changes
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : null}

      {notifyPreset ? (
        <SendNotificationModal
          preset={notifyPreset}
          onClose={() => setNotifyPreset(null)}
        />
      ) : null}
    </div>
  );
}

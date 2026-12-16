"use client";

import React, { useState } from "react";
import { AlertCircle, Loader2, Plus, UserCheck, UserX } from "lucide-react";
import {
  createStaffUser,
  updateStaffUser,
} from "@/controllers/authController";
import { StaffUser, UserRole } from "@/models/models";
import { ApiError } from "@/utils/api";

const ROLE_OPTIONS: Array<{ value: UserRole; label: string }> = [
  { value: "owner", label: "Owner / Super Admin" },
  { value: "site_engineer", label: "Site Engineer" },
  { value: "accounts_sales", label: "Accounts & Sales Team" },
];

export function UsersDirectoryClient({
  initialUsers,
  currentUserId,
}: {
  initialUsers: StaffUser[];
  currentUserId: number;
}) {
  const [users, setUsers] = useState<StaffUser[]>(initialUsers);
  const [error, setError] = useState<string | null>(null);

  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<UserRole>("site_engineer");
  const [password, setPassword] = useState("");
  const [saving, setSaving] = useState(false);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const created = await createStaffUser({
        full_name: fullName,
        phone,
        email: email || null,
        role,
        password,
      });
      setUsers((prev) => [...prev, created]);
      setFullName("");
      setPhone("");
      setEmail("");
      setPassword("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to add user.");
    } finally {
      setSaving(false);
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
          Create role-scoped accounts for Site Engineers and Accounts & Sales
          staff.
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
            required
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="Mobile number"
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
        </form>
      </section>

      <section className="rounded-2xl border border-spr-border bg-spr-surface p-6">
        <h2 className="mb-4 text-base font-semibold">Staff Directory</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-spr-border text-xs uppercase text-spr-text-muted">
                <th className="py-2.5 pr-4">Name</th>
                <th className="py-2.5 pr-4">Mobile</th>
                <th className="py-2.5 pr-4">Role</th>
                <th className="py-2.5 pr-4">Status</th>
                <th className="py-2.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-spr-border">
              {users.map((u) => (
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
                    {u.id !== currentUserId && (
                      <button
                        type="button"
                        onClick={() => void handleToggleActive(u)}
                        className="rounded-lg border border-spr-border bg-spr-subtle px-3 py-1 text-xs font-medium text-spr-text-primary hover:bg-spr-elevated"
                      >
                        {u.is_active ? "Deactivate" : "Activate"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

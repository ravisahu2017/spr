"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, KeyRound, Loader2, Phone, Shield } from "lucide-react";
import { loginStaff } from "@/controllers/authController";
import { ApiError } from "@/utils/api";
import {
  sanitizeIndianMobileInput,
  validateIndianMobile,
} from "@/utils/validators";

const DEV_ACCOUNTS = [
  {
    label: "Owner / Super Admin",
    phone: "9999000001",
    password: "owner123",
  },
  {
    label: "Site Engineer",
    phone: "9999000002",
    password: "engineer123",
  },
  {
    label: "Accounts & Sales",
    phone: "9999000003",
    password: "sales123",
  },
];

export function LoginForm({ showDevQuickFill }: { showDevQuickFill: boolean }) {
  const router = useRouter();
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const phoneCheck = validateIndianMobile(phone, "Mobile number");
    if (phoneCheck.error) {
      setError(phoneCheck.error);
      return;
    }
    setError(null);
    setSubmitting(true);

    try {
      const session = await loginStaff({ phone: phoneCheck.value, password });
      if (typeof window !== "undefined") {
        window.localStorage.setItem("session_token", session.session_token);
        window.localStorage.setItem("user_name", session.user.full_name);
      }
      router.push("/dashboard");
      router.refresh();
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Unable to reach authentication service.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <div className="flex items-start gap-2.5 rounded-xl border border-spr-error/30 bg-spr-error/10 p-3 text-sm text-spr-error">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="space-y-1.5">
          <label
            htmlFor="phone"
            className="block text-xs font-medium text-spr-text-secondary"
          >
            Mobile Number
          </label>
          <div className="relative">
            <Phone className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-spr-text-muted" />
            <input
              id="phone"
              type="tel"
              inputMode="numeric"
              maxLength={14}
              required
              value={phone}
              onChange={(e) => setPhone(sanitizeIndianMobileInput(e.target.value))}
              placeholder="e.g. 9999000001"
              className="w-full rounded-xl border border-spr-border bg-spr-subtle py-2.5 pr-3 pl-9 text-sm text-spr-text-primary placeholder:text-spr-text-muted focus:border-spr-accent focus:outline-none"
            />
          </div>
        </div>

        <div className="space-y-1.5">
          <label
            htmlFor="password"
            className="block text-xs font-medium text-spr-text-secondary"
          >
            Password
          </label>
          <div className="relative">
            <KeyRound className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-spr-text-muted" />
            <input
              id="password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              className="w-full rounded-xl border border-spr-border bg-spr-subtle py-2.5 pr-3 pl-9 text-sm text-spr-text-primary placeholder:text-spr-text-muted focus:border-spr-accent focus:outline-none"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-spr-accent px-4 py-2.5 text-sm font-medium text-spr-text-inverse transition hover:bg-spr-accent-hover disabled:opacity-60"
        >
          {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
          {submitting ? "Signing in..." : "Sign In"}
        </button>
      </form>

      {showDevQuickFill && (
        <div className="space-y-2.5 border-t border-spr-border pt-4">
          <div className="flex items-center gap-1.5 text-xs font-medium text-spr-text-muted">
            <Shield className="h-3.5 w-3.5 text-spr-accent" />
            Development Quick-Fill Accounts
          </div>
          <div className="grid gap-2">
            {DEV_ACCOUNTS.map((acct) => (
              <button
                key={acct.phone}
                type="button"
                onClick={() => {
                  setPhone(acct.phone);
                  setPassword(acct.password);
                  setError(null);
                }}
                className="flex items-center justify-between rounded-lg border border-spr-border bg-spr-subtle px-3 py-2 text-left text-xs transition hover:bg-spr-elevated"
              >
                <span className="font-medium text-spr-text-primary">
                  {acct.label}
                </span>
                <span className="font-mono text-spr-text-muted">
                  {acct.phone}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

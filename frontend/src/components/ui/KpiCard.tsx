"use client";

import React from "react";

export type KpiCardVariant =
  | "solid-emerald"
  | "solid-terracotta"
  | "solid-indigo"
  | "tint-error"
  | "tint-warning"
  | "tint-success"
  | "tint-indigo"
  | "neutral";

export interface KpiCardProps {
  label: React.ReactNode;
  value: React.ReactNode;
  subtitle?: React.ReactNode;
  variant?: KpiCardVariant;
  icon?: React.ReactNode;
  size?: "md" | "sm";
  className?: string;
  onClick?: () => void;
}

interface VariantStyle {
  container: string;
  label: string;
  value: string;
  subtitle: string;
  iconBox: string;
  dotClass?: string;
}

const VARIANT_STYLES: Record<KpiCardVariant, VariantStyle> = {
  "solid-emerald": {
    container:
      "spr-kpi-solid-emerald border border-transparent text-spr-text-inverse shadow-sm",
    label: "text-spr-text-inverse/85",
    value: "text-spr-text-inverse",
    subtitle: "text-spr-text-inverse/80",
    iconBox: "bg-spr-surface/20 text-spr-text-inverse",
  },
  "solid-terracotta": {
    container:
      "spr-kpi-solid-terracotta border border-transparent text-spr-text-inverse shadow-sm",
    label: "text-spr-text-inverse/85",
    value: "text-spr-text-inverse",
    subtitle: "text-spr-text-inverse/80",
    iconBox: "bg-spr-surface/20 text-spr-text-inverse",
  },
  "solid-indigo": {
    container:
      "spr-kpi-solid-indigo border border-transparent text-spr-text-inverse shadow-sm",
    label: "text-spr-text-inverse/85",
    value: "text-spr-text-inverse",
    subtitle: "text-spr-text-inverse/80",
    iconBox: "bg-spr-surface/20 text-spr-text-inverse",
  },
  "tint-error": {
    container: "border border-spr-tint-error-border bg-spr-tint-error-bg",
    label: "text-spr-tint-error-label",
    value: "text-spr-tint-error-value",
    subtitle: "text-spr-tint-error-label/80",
    iconBox: "bg-spr-tint-error-dot/15 text-spr-tint-error-label",
    dotClass: "bg-spr-tint-error-dot",
  },
  "tint-warning": {
    container: "border border-spr-tint-warning-border bg-spr-tint-warning-bg",
    label: "text-spr-tint-warning-label",
    value: "text-spr-tint-warning-value",
    subtitle: "text-spr-tint-warning-label/80",
    iconBox: "bg-spr-tint-warning-dot/15 text-spr-tint-warning-label",
    dotClass: "bg-spr-tint-warning-dot",
  },
  "tint-success": {
    container: "border border-spr-tint-success-border bg-spr-tint-success-bg",
    label: "text-spr-tint-success-label",
    value: "text-spr-tint-success-value",
    subtitle: "text-spr-tint-success-label/80",
    iconBox: "bg-spr-tint-success-dot/15 text-spr-tint-success-label",
    dotClass: "bg-spr-tint-success-dot",
  },
  "tint-indigo": {
    container: "border border-spr-tint-indigo-border bg-spr-tint-indigo-bg",
    label: "text-spr-tint-indigo-label",
    value: "text-spr-tint-indigo-value",
    subtitle: "text-spr-tint-indigo-label/80",
    iconBox: "bg-spr-tint-indigo-dot/15 text-spr-tint-indigo-label",
    dotClass: "bg-spr-tint-indigo-dot",
  },
  neutral: {
    container: "border border-spr-border bg-spr-surface",
    label: "text-spr-text-muted",
    value: "text-spr-text-primary",
    subtitle: "text-spr-text-secondary",
    iconBox: "bg-spr-subtle text-spr-text-secondary",
  },
};

export function KpiCard({
  label,
  value,
  subtitle,
  variant = "neutral",
  icon,
  size = "md",
  className = "",
  onClick,
}: KpiCardProps) {
  const styles = VARIANT_STYLES[variant];
  const isCompact = size === "sm";

  const content = (
    <div className="flex items-start justify-between gap-3">
      <div className="min-w-0 flex-1">
        <div
          className={`flex items-start gap-1.5 text-[11px] font-bold uppercase tracking-wider ${styles.label}`}
        >
          {styles.dotClass && (
            <span
              className={`mt-1 h-2 w-2 shrink-0 rounded-full ${styles.dotClass}`}
              aria-hidden="true"
            />
          )}
          <span className="min-w-0 leading-snug">{label}</span>
        </div>
        <div
          className={`mt-1.5 font-extrabold tracking-tight tabular-nums ${
            isCompact ? "text-xl sm:text-2xl" : "text-2xl sm:text-[26px]"
          } leading-tight ${styles.value}`}
        >
          {value}
        </div>
        {subtitle && (
          <div className={`mt-1 text-xs font-medium ${styles.subtitle}`}>
            {subtitle}
          </div>
        )}
      </div>
      {icon && (
        <div
          className={`flex shrink-0 items-center justify-center rounded-xl ${
            isCompact ? "h-8 w-8" : "h-10 w-10"
          } ${styles.iconBox}`}
        >
          {icon}
        </div>
      )}
    </div>
  );

  const baseClass = `rounded-2xl transition ${
    isCompact ? "px-3.5 py-3" : "p-4 sm:p-5"
  } ${styles.container} ${
    onClick ? "cursor-pointer text-left hover:brightness-[0.98]" : ""
  } ${className}`;

  if (onClick) {
    return (
      <button type="button" onClick={onClick} className={`w-full ${baseClass}`}>
        {content}
      </button>
    );
  }

  return <div className={baseClass}>{content}</div>;
}

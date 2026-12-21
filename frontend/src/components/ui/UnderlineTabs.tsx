"use client";

import React from "react";
import type { LucideIcon } from "lucide-react";

export interface UnderlineTabItem<T extends string = string> {
  id: T;
  label: string;
  icon?: LucideIcon;
  count?: number;
}

export interface UnderlineTabsProps<T extends string = string> {
  tabs: ReadonlyArray<UnderlineTabItem<T>>;
  activeId: T;
  onChange: (id: T) => void;
  ariaLabel?: string;
  trailing?: React.ReactNode;
  className?: string;
}

export function UnderlineTabs<T extends string = string>({
  tabs,
  activeId,
  onChange,
  ariaLabel = "Section tabs",
  trailing,
  className = "",
}: UnderlineTabsProps<T>) {
  return (
    <div
      className={`flex items-end justify-between gap-3 border-b border-spr-border ${className}`}
    >
      <div
        role="tablist"
        aria-label={ariaLabel}
        className="flex min-w-0 flex-1 items-center gap-1 overflow-x-auto sm:gap-2"
      >
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const active = activeId === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => onChange(tab.id)}
              className={`group relative -mb-px inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap border-b-2 px-3 py-2.5 text-xs transition-colors sm:px-3.5 sm:text-[13px] ${
                active
                  ? "border-spr-accent font-semibold text-spr-text-primary"
                  : "border-transparent font-medium text-spr-text-muted hover:border-spr-border hover:text-spr-text-primary"
              }`}
            >
              {Icon && (
                <Icon
                  className={`h-3.5 w-3.5 shrink-0 transition-colors ${
                    active
                      ? "text-spr-accent"
                      : "text-spr-text-muted group-hover:text-spr-text-secondary"
                  }`}
                />
              )}
              <span>{tab.label}</span>
              {tab.count !== undefined && (
                <span
                  className={`ml-0.5 rounded-full px-1.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums ${
                    active
                      ? "bg-spr-accent/15 text-spr-accent"
                      : "bg-spr-subtle text-spr-text-muted"
                  }`}
                >
                  {tab.count}
                </span>
              )}
            </button>
          );
        })}
      </div>
      {trailing && <div className="mb-1.5 shrink-0">{trailing}</div>}
    </div>
  );
}

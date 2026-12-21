"use client";

import React from "react";
import Link from "next/link";
import { SlidersHorizontal } from "lucide-react";
import type { MasterTabId } from "@/utils/masterTabs";

export type { MasterTabId };

export interface ManageMasterLinkProps {
  tab: MasterTabId;
  isOwner: boolean;
  label?: string;
  onClick?: () => void;
  className?: string;
}

/**
 * Owner-only contextual link to open the matching configurable list in Settings (/masters?tab=...).
 * Renders null for non-Owner roles so restricted staff never see admin Settings links.
 */
export function ManageMasterLink({
  tab,
  isOwner,
  label = "Edit list",
  onClick,
  className = "",
}: ManageMasterLinkProps) {
  if (!isOwner) return null;

  return (
    <Link
      href={`/masters?tab=${tab}`}
      onClick={onClick}
      title="Open Settings & Lists to add or edit options"
      className={`inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-[11px] font-medium text-spr-text-link hover:underline ${className}`}
    >
      <SlidersHorizontal className="h-3 w-3 shrink-0" />
      <span>{label}</span>
    </Link>
  );
}

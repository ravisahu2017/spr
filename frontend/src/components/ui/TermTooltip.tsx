"use client";

import React, { useEffect, useId, useRef, useState } from "react";
import { HelpCircle } from "lucide-react";
import { GLOSSARY_TERMS, GlossaryTermKey } from "@/utils/glossary";

export interface TermTooltipProps {
  term: GlossaryTermKey;
  label?: React.ReactNode;
  align?: "left" | "center" | "right";
  className?: string;
}

interface PopoverCoords {
  top: number;
  left: number;
  placeAbove: boolean;
}

export function TermTooltip({
  term,
  label,
  align = "center",
  className = "",
}: TermTooltipProps) {
  const entry = GLOSSARY_TERMS[term];
  const [open, setOpen] = useState(false);
  const [pinned, setPinned] = useState(false);
  const [coords, setCoords] = useState<PopoverCoords | null>(null);
  const containerRef = useRef<HTMLSpanElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const tooltipId = useId();

  useEffect(() => {
    if (!open) return;

    const updatePosition = () => {
      const btn = triggerRef.current;
      if (!btn) return;
      const rect = btn.getBoundingClientRect();
      const boxWidth = Math.min(288, window.innerWidth - 24);
      let left =
        align === "left"
          ? rect.left
          : align === "right"
            ? rect.right - boxWidth
            : rect.left + rect.width / 2 - boxWidth / 2;
      left = Math.max(12, Math.min(left, window.innerWidth - boxWidth - 12));

      const spaceBelow = window.innerHeight - rect.bottom;
      const placeAbove = spaceBelow < 150 && rect.top > 150;
      const top = placeAbove ? rect.top - 8 : rect.bottom + 8;
      setCoords({ top, left, placeAbove });
    };

    updatePosition();

    const handlePointerDown = (event: PointerEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(event.target as Node)
      ) {
        setOpen(false);
        setPinned(false);
      }
    };

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
        setPinned(false);
      }
    };

    window.addEventListener("scroll", updatePosition, true);
    window.addEventListener("resize", updatePosition);
    document.addEventListener("pointerdown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      window.removeEventListener("scroll", updatePosition, true);
      window.removeEventListener("resize", updatePosition);
      document.removeEventListener("pointerdown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open, align]);

  return (
    <span
      ref={containerRef}
      className={`relative inline-flex items-center gap-1 align-middle ${className}`}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => {
        if (!pinned) setOpen(false);
      }}
    >
      {label !== undefined && <span>{label}</span>}
      <button
        ref={triggerRef}
        type="button"
        aria-label={`What does ${entry.term} mean?`}
        aria-expanded={open}
        aria-describedby={open ? tooltipId : undefined}
        onClick={(e) => {
          e.stopPropagation();
          setPinned((prev) => {
            const next = !prev;
            setOpen(next);
            return next;
          });
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => {
          if (!pinned) setOpen(false);
        }}
        className="inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-current opacity-75 transition hover:opacity-100 hover:text-spr-accent focus:opacity-100 focus:text-spr-accent focus:outline-none"
      >
        <HelpCircle className="h-3.5 w-3.5" />
      </button>

      {open && coords && (
        <span
          id={tooltipId}
          role="tooltip"
          style={{
            top: coords.top,
            left: coords.left,
            transform: coords.placeAbove ? "translateY(-100%)" : undefined,
          }}
          className="fixed z-[70] w-72 max-w-[calc(100vw-24px)] whitespace-normal break-words rounded-xl border border-spr-border bg-spr-inverse p-3 text-left font-normal normal-case tracking-normal text-spr-text-inverse shadow-[var(--theme-shadow-medium)]"
        >
          <span className="block text-[11px] font-semibold uppercase tracking-wide text-spr-accent">
            {entry.term} · {entry.title}
          </span>
          <span className="mt-1 block text-xs leading-relaxed text-spr-text-inverse/90">
            {entry.summary}
          </span>
        </span>
      )}
    </span>
  );
}

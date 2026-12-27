"use client";

import React, { useRef, useState } from "react";
import { cn } from "@/lib/utils";

export type GlassVariant =
  | "light-frost"
  | "forest-glass"
  | "obsidian-dark"
  | "nav-float"
  | "dashboard-elevated"
  | "interactive-hover"
  | "modal-glass"
  | "chart-glass";

interface GlassPanelProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: GlassVariant;
  specular?: boolean;
  grain?: boolean;
  cursorLabel?: string;
}

const VARIANT_CLASSES: Record<GlassVariant, string> = {
  "light-frost": "glass-v-light-frost",
  "forest-glass": "glass-v-forest",
  "obsidian-dark": "glass-v-obsidian",
  "nav-float": "glass-v-nav",
  "dashboard-elevated": "glass-v-dashboard",
  "interactive-hover": "glass-v-interactive",
  "modal-glass": "glass-v-modal",
  "chart-glass": "glass-v-chart",
};

/**
 * Dedicated HARVESTIQ Glassmorphism Surface System (8 curated variants).
 * Includes inner specular edge highlights, optional subtle grain texture,
 * and pointer-reactive glare reflection that never blurs or obscures content.
 */
export function GlassPanel({
  variant = "light-frost",
  specular = false,
  grain = false,
  cursorLabel,
  className,
  children,
  onPointerMove,
  onPointerLeave,
  ...rest
}: GlassPanelProps) {
  const ref = useRef<HTMLDivElement | null>(null);
  const [pointer, setPointer] = useState<{ x: number; y: number } | null>(null);
  const isDark = variant === "forest-glass" || variant === "obsidian-dark";

  return (
    <div
      ref={ref}
      data-cursor={cursorLabel}
      onPointerMove={(e) => {
        if (specular && ref.current) {
          const rect = ref.current.getBoundingClientRect();
          setPointer({ x: e.clientX - rect.left, y: e.clientY - rect.top });
        }
        onPointerMove?.(e);
      }}
      onPointerLeave={(e) => {
        if (specular) setPointer(null);
        onPointerLeave?.(e);
      }}
      className={cn(
        "relative overflow-hidden rounded-[22px] transition-[border-color,box-shadow,transform] duration-300",
        VARIANT_CLASSES[variant],
        className
      )}
      {...rest}
    >
      {/* Top hairline inner specular reflection */}
      <div
        aria-hidden="true"
        className={cn(
          "pointer-events-none absolute inset-x-0 top-0 h-px z-20",
          isDark
            ? "bg-gradient-to-r from-transparent via-gold/45 to-transparent"
            : "bg-gradient-to-r from-transparent via-white/95 to-transparent"
        )}
      />

      {/* Optional subtle film-grain atmosphere */}
      {grain && <div aria-hidden="true" className="pointer-events-none absolute inset-0 hiq-noise opacity-[0.035] z-0" />}

      {/* Pointer-tracking specular light sheen */}
      {specular && pointer && (
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -inset-px z-10 transition-opacity duration-200"
          style={{
            background: isDark
              ? `radial-gradient(360px circle at ${pointer.x}px ${pointer.y}px, rgba(210,183,124,0.16), rgba(124,151,128,0.05) 38%, transparent 70%)`
              : `radial-gradient(340px circle at ${pointer.x}px ${pointer.y}px, rgba(255,255,255,0.62), rgba(210,183,124,0.09) 40%, transparent 72%)`,
          }}
        />
      )}

      <div className="relative z-10 h-full">{children}</div>
    </div>
  );
}

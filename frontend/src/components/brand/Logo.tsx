"use client";

import React from "react";
import { cn } from "@/lib/utils";

interface LogoProps {
  variant?: "full" | "icon";
  theme?: "light" | "dark";
  className?: string;
  height?: number;
}

/**
 * Renders the approved HARVESTIQ brand mark derived directly from the
 * supplied master logo asset. Preserves exact aspect ratio and clear space.
 */
export function Logo({
  variant = "full",
  theme = "light",
  className,
  height = 38,
}: LogoProps) {
  if (variant === "icon") {
    const src =
      theme === "dark"
        ? "/brand/harvestiq-icon-dark.png"
        : "/brand/harvestiq-icon.png";
    return (
      <img
        src={src}
        alt="HARVESTIQ"
        width={height}
        height={height}
        style={{ height, width: height }}
        className={cn("object-contain select-none shrink-0", className)}
        draggable={false}
      />
    );
  }

  const src =
    theme === "dark"
      ? "/brand/harvestiq-logo-dark.png"
      : "/brand/harvestiq-logo-full.png";
  // Full logo natural aspect ratio is 1500 / 360 = 4.167
  const width = Math.round(height * (1500 / 360));
  return (
    <img
      src={src}
      alt="HARVESTIQ — Agricultural Market Intelligence"
      width={width}
      height={height}
      style={{ height, width: "auto" }}
      className={cn("object-contain select-none shrink-0", className)}
      draggable={false}
    />
  );
}

"use client";

import React, { useRef } from "react";
import Link from "next/link";
import { motion, useMotionValue, useSpring } from "framer-motion";
import { MOTION_SPRING } from "@/lib/motion";
import { cn } from "@/lib/utils";

interface MagneticProps {
  children: React.ReactNode;
  className?: string;
  strength?: number;
  cursorLabel?: string;
  href?: string;
  onClick?: () => void;
  type?: "button" | "submit" | "reset";
  disabled?: boolean;
  "aria-label"?: string;
}

/**
 * Tactile spring-based magnetic button/link with directional elastic pull on desktop
 * and crisp scale press feedback. Automatically stays stationary on touch/reduced-motion.
 */
export function MagneticButton({
  children,
  className,
  strength = 0.28,
  cursorLabel,
  href,
  onClick,
  type = "button",
  disabled,
  "aria-label": ariaLabel,
}: MagneticProps) {
  const ref = useRef<HTMLElement | null>(null);
  const mx = useMotionValue(0);
  const my = useMotionValue(0);
  const sx = useSpring(mx, MOTION_SPRING.magnetic);
  const sy = useSpring(my, MOTION_SPRING.magnetic);

  const handleMove = (e: React.PointerEvent) => {
    if (disabled || e.pointerType !== "mouse" || !ref.current) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const rect = ref.current.getBoundingClientRect();
    const cx = rect.left + rect.width / 2;
    const cy = rect.top + rect.height / 2;
    mx.set((e.clientX - cx) * strength);
    my.set((e.clientY - cy) * strength);
  };

  const handleLeave = () => {
    mx.set(0);
    my.set(0);
  };

  const sharedClass = cn(
    "relative inline-flex items-center justify-center gap-2 overflow-hidden select-none cursor-pointer will-change-transform",
    disabled && "opacity-50 cursor-not-allowed",
    className
  );

  if (href) {
    return (
      <motion.div
        style={{ x: sx, y: sy }}
        whileTap={{ scale: 0.96 }}
        transition={MOTION_SPRING.tactile}
        className="inline-block"
      >
        <Link
          ref={ref as React.RefObject<HTMLAnchorElement>}
          href={href}
          onPointerMove={handleMove}
          onPointerLeave={handleLeave}
          data-cursor={cursorLabel}
          aria-label={ariaLabel}
          className={sharedClass}
        >
          {children}
        </Link>
      </motion.div>
    );
  }

  return (
    <motion.button
      ref={ref as React.RefObject<HTMLButtonElement>}
      type={type}
      disabled={disabled}
      onClick={onClick}
      onPointerMove={handleMove}
      onPointerLeave={handleLeave}
      data-cursor={cursorLabel}
      aria-label={ariaLabel}
      style={{ x: sx, y: sy }}
      whileTap={disabled ? undefined : { scale: 0.95 }}
      transition={MOTION_SPRING.tactile}
      className={sharedClass}
    >
      {children}
    </motion.button>
  );
}

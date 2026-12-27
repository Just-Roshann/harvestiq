"use client";

import React, { useEffect, useState } from "react";
import { motion, useMotionValue, useSpring } from "framer-motion";
import { MOTION_SPRING } from "@/lib/motion";

/**
 * Desktop-only interactive trailing cursor system.
 * Displays a crisp spring dot + lagged translucent ring that expands with
 * context-aware labels when hovering elements with `data-cursor="..."`.
 * Completely disabled on touch devices and when `prefers-reduced-motion` is enabled.
 */
export function CustomCursor() {
  const [enabled, setEnabled] = useState(false);
  const [visible, setVisible] = useState(false);
  const [pressed, setPressed] = useState(false);
  const [hoverInteractive, setHoverInteractive] = useState(false);
  const [label, setLabel] = useState<string>("");

  const rawX = useMotionValue(-100);
  const rawY = useMotionValue(-100);
  const dotX = useSpring(rawX, MOTION_SPRING.cursor);
  const dotY = useSpring(rawY, MOTION_SPRING.cursor);
  const ringX = useSpring(rawX, MOTION_SPRING.cursorRing);
  const ringY = useSpring(rawY, MOTION_SPRING.cursorRing);

  useEffect(() => {
    const finePointer = window.matchMedia("(pointer: fine) and (hover: hover)").matches;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!finePointer || reduced) return;
    setEnabled(true);

    const onMove = (e: PointerEvent) => {
      rawX.set(e.clientX);
      rawY.set(e.clientY);
      if (!visible) setVisible(true);

      const el = e.target as HTMLElement | null;
      const cursorTarget = el?.closest?.("[data-cursor]") as HTMLElement | null;
      const interactive = el?.closest?.("a, button, [role='button'], input, select");
      if (cursorTarget && cursorTarget.dataset.cursor) {
        setLabel(cursorTarget.dataset.cursor);
        setHoverInteractive(true);
      } else if (interactive) {
        setLabel("");
        setHoverInteractive(true);
      } else {
        setLabel("");
        setHoverInteractive(false);
      }
    };

    const onLeave = () => setVisible(false);
    const onDown = () => setPressed(true);
    const onUp = () => setPressed(false);

    window.addEventListener("pointermove", onMove, { passive: true });
    document.addEventListener("pointerleave", onLeave);
    window.addEventListener("pointerdown", onDown);
    window.addEventListener("pointerup", onUp);

    return () => {
      window.removeEventListener("pointermove", onMove);
      document.removeEventListener("pointerleave", onLeave);
      window.removeEventListener("pointerdown", onDown);
      window.removeEventListener("pointerup", onUp);
    };
  }, [rawX, rawY, visible]);

  if (!enabled) return null;

  return (
    <div aria-hidden="true" className="pointer-events-none fixed inset-0 z-[120] overflow-hidden">
      {/* Trailing translucent magnetic ring / pill */}
      <motion.div
        style={{
          x: ringX,
          y: ringY,
          translateX: "-50%",
          translateY: "-50%",
        }}
        animate={{
          opacity: visible ? 1 : 0,
          scale: pressed ? 0.86 : 1,
          width: label ? 84 : hoverInteractive ? 46 : 28,
          height: label ? 30 : hoverInteractive ? 46 : 28,
          backgroundColor: label
            ? "rgba(20, 35, 30, 0.92)"
            : hoverInteractive
              ? "rgba(210, 183, 124, 0.14)"
              : "rgba(210, 183, 124, 0.0)",
          borderColor: label || hoverInteractive ? "rgba(210, 183, 124, 0.72)" : "rgba(124, 151, 128, 0.45)",
        }}
        transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}
        className="absolute top-0 left-0 rounded-full border backdrop-blur-[4px] flex items-center justify-center"
      >
        {label && (
          <span className="text-[9.5px] font-mono font-bold tracking-[0.14em] text-gold uppercase whitespace-nowrap">
            {label}
          </span>
        )}
      </motion.div>

      {/* Precise center dot */}
      <motion.div
        style={{
          x: dotX,
          y: dotY,
          translateX: "-50%",
          translateY: "-50%",
        }}
        animate={{
          opacity: visible && !label ? 1 : 0,
          scale: pressed ? 1.5 : hoverInteractive ? 0.6 : 1,
        }}
        transition={{ duration: 0.14 }}
        className="absolute top-0 left-0 w-1.5 h-1.5 rounded-full bg-gold shadow-[0_0_8px_rgba(210,183,124,0.85)]"
      />
    </div>
  );
}

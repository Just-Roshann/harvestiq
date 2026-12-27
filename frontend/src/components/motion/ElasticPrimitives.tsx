"use client";

import React, { useEffect, useRef, useState } from "react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";
import { MOTION_EASE, MOTION_SPRING } from "@/lib/motion";
import { cn } from "@/lib/utils";

/**
 * HARVESTIQ Elastic Scroll Surface
 * Subscribes to `--hiq-scroll-vel` emitted by Lenis/SmoothScrollProvider and applies
 * a subtle, damped velocity-dependent vertical stretch & micro-skew while counter-scaling
 * foreground content so text and financial figures NEVER distort.
 */
export function ElasticSurface({
  children,
  className,
  intensity = 1,
}: {
  children: React.ReactNode;
  className?: string;
  intensity?: number;
}) {
  const outerRef = useRef<HTMLDivElement | null>(null);
  const innerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    let rafId = 0;
    let currentStretch = 0;
    let currentSkew = 0;

    const tick = () => {
      const rawVel = Number(document.documentElement.dataset.scrollVel || "0");
      const targetStretch = Math.max(-0.045, Math.min(0.045, rawVel * 0.00055 * intensity));
      const targetSkew = Math.max(-1.6, Math.min(1.6, rawVel * 0.018 * intensity));

      currentStretch += (targetStretch - currentStretch) * 0.14;
      currentSkew += (targetSkew - currentSkew) * 0.14;

      if (Math.abs(currentStretch) < 0.0004) currentStretch = 0;
      if (Math.abs(currentSkew) < 0.01) currentSkew = 0;

      const sy = 1 + Math.abs(currentStretch);
      const sx = 1 - Math.abs(currentStretch) * 0.25;
      const invSy = 1 / sy;
      const invSx = 1 / sx;

      if (outerRef.current) {
        outerRef.current.style.transform =
          currentStretch === 0 && currentSkew === 0
            ? "none"
            : `scaleY(${sy.toFixed(4)}) scaleX(${sx.toFixed(4)}) skewY(${currentSkew.toFixed(3)}deg)`;
      }
      if (innerRef.current) {
        innerRef.current.style.transform =
          currentStretch === 0 && currentSkew === 0
            ? "none"
            : `scaleY(${invSy.toFixed(4)}) scaleX(${invSx.toFixed(4)}) skewY(${(-currentSkew).toFixed(3)}deg)`;
      }
      rafId = requestAnimationFrame(tick);
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [intensity]);

  return (
    <div ref={outerRef} className={cn("will-change-transform origin-center", className)}>
      <div ref={innerRef} className="will-change-transform h-full">
        {children}
      </div>
    </div>
  );
}

/**
 * 3D Perspective Tilt Glass Card with specular sheen and spring settling.
 */
export function TiltGlassCard({
  children,
  className,
  dark = false,
  maxTilt = 6,
  cursorLabel,
}: {
  children: React.ReactNode;
  className?: string;
  dark?: boolean;
  maxTilt?: number;
  cursorLabel?: string;
}) {
  const ref = useRef<HTMLDivElement | null>(null);
  const px = useMotionValue(0.5);
  const py = useMotionValue(0.5);
  const [hovered, setHovered] = useState(false);

  const rotateY = useSpring(useTransform(px, [0, 1], [-maxTilt, maxTilt]), MOTION_SPRING.card);
  const rotateX = useSpring(useTransform(py, [0, 1], [maxTilt, -maxTilt]), MOTION_SPRING.card);

  const [spot, setSpot] = useState<{ x: number; y: number }>({ x: 50, y: 50 });

  return (
    <div style={{ perspective: 1100 }} className="h-full">
      <motion.div
        ref={ref}
        data-cursor={cursorLabel}
        onPointerMove={(e) => {
          if (e.pointerType !== "mouse" || !ref.current) return;
          if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
          const rect = ref.current.getBoundingClientRect();
          const nx = (e.clientX - rect.left) / Math.max(rect.width, 1);
          const ny = (e.clientY - rect.top) / Math.max(rect.height, 1);
          px.set(nx);
          py.set(ny);
          setSpot({ x: nx * 100, y: ny * 100 });
          setHovered(true);
        }}
        onPointerLeave={() => {
          px.set(0.5);
          py.set(0.5);
          setHovered(false);
        }}
        style={{ rotateX, rotateY, transformStyle: "preserve-3d" }}
        className={cn(
          "relative h-full overflow-hidden rounded-[22px] transition-[border-color,box-shadow] duration-300",
          dark ? "glass-v-obsidian" : "glass-v-light-frost",
          className
        )}
      >
        <div
          aria-hidden="true"
          className={cn(
            "pointer-events-none absolute inset-x-0 top-0 h-px z-20",
            dark
              ? "bg-gradient-to-r from-transparent via-gold/50 to-transparent"
              : "bg-gradient-to-r from-transparent via-white to-transparent"
          )}
        />
        {hovered && (
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 z-10 transition-opacity duration-200"
            style={{
              background: dark
                ? `radial-gradient(circle at ${spot.x}% ${spot.y}%, rgba(210,183,124,0.18), transparent 58%)`
                : `radial-gradient(circle at ${spot.x}% ${spot.y}%, rgba(255,255,255,0.68), rgba(210,183,124,0.08) 45%, transparent 68%)`,
            }}
          />
        )}
        <div className="relative z-10 h-full">{children}</div>
      </motion.div>
    </div>
  );
}

/**
 * Masked editorial headline reveal triggered on viewport entry.
 */
export function RevealHeading({
  children,
  className,
  delay = 0,
}: {
  children: React.ReactNode;
  className?: string;
  delay?: number;
}) {
  return (
    <div className="overflow-hidden">
      <motion.div
        initial={{ y: "105%", opacity: 0 }}
        whileInView={{ y: "0%", opacity: 1 }}
        viewport={{ once: true, margin: "-50px" }}
        transition={{ duration: 0.72, delay, ease: MOTION_EASE.cinematic }}
        className={className}
      >
        {children}
      </motion.div>
    </div>
  );
}

/**
 * Refined hairline Scroll Progress bar synced cleanly with page scroll.
 */
export function ScrollProgress() {
  const [pct, setPct] = useState(0);

  useEffect(() => {
    const update = () => {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      setPct(max > 0 ? Math.min(100, Math.max(0, (window.scrollY / max) * 100)) : 0);
    };
    update();
    window.addEventListener("scroll", update, { passive: true });
    return () => window.removeEventListener("scroll", update);
  }, []);

  return (
    <div aria-hidden="true" className="fixed top-0 left-0 right-0 h-[2.5px] z-[80] bg-transparent pointer-events-none">
      <div
        className="h-full bg-gradient-to-r from-sage-olive via-gold to-gold-light shadow-[0_0_12px_rgba(210,183,124,0.75)] transition-[width] duration-75 ease-out"
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}

/**
 * Smooth animated financial number counter with tabular numerals.
 */
export function FinancialMetric({
  value,
  prefix = "₹",
  suffix = "",
  decimals = 0,
  className,
}: {
  value: number | null | undefined;
  prefix?: string;
  suffix?: string;
  decimals?: number;
  className?: string;
}) {
  const [display, setDisplay] = useState(value ?? 0);
  const prevRef = useRef(value ?? 0);

  useEffect(() => {
    if (value === null || value === undefined || Number.isNaN(value)) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setDisplay(value);
      prevRef.current = value;
      return;
    }
    const start = prevRef.current;
    const end = value;
    const duration = 560;
    const t0 = performance.now();
    let raf = 0;

    const step = (now: number) => {
      const p = Math.min(1, (now - t0) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      setDisplay(start + (end - start) * eased);
      if (p < 1) raf = requestAnimationFrame(step);
      else prevRef.current = end;
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [value]);

  if (value === null || value === undefined || Number.isNaN(value)) {
    return <span className={className}>—</span>;
  }

  const sign = display < 0 ? "-" : "";
  const formatted = new Intl.NumberFormat("en-IN", {
    maximumFractionDigits: decimals,
    minimumFractionDigits: decimals,
  }).format(Math.abs(display));

  return (
    <span className={cn("tabular-nums font-mono", className)}>
      {sign}
      {prefix}
      {formatted}
      {suffix}
    </span>
  );
}

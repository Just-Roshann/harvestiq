"use client";

import React, { useRef, useState } from "react";
import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

export function Reveal({
  children,
  className,
  delay = 0,
  y = 22,
}: {
  children: React.ReactNode;
  className?: string;
  delay?: number;
  y?: number;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ duration: 0.62, delay, ease: [0.22, 1, 0.36, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  );
}

/**
 * Refined card with subtle cursor-reactive specular spotlight.
 * Essential functionality never depends on hover.
 */
export function SpotlightCard({
  children,
  className,
  dark = false,
}: {
  children: React.ReactNode;
  className?: string;
  dark?: boolean;
}) {
  const ref = useRef<HTMLDivElement | null>(null);
  const [pos, setPos] = useState<{ x: number; y: number } | null>(null);

  return (
    <div
      ref={ref}
      onPointerMove={(e) => {
        const rect = ref.current?.getBoundingClientRect();
        if (!rect) return;
        setPos({ x: e.clientX - rect.left, y: e.clientY - rect.top });
      }}
      onPointerLeave={() => setPos(null)}
      className={cn(
        "relative overflow-hidden rounded-2xl border transition-all duration-300",
        dark
          ? "bg-forest-soft/70 border-gold/15 text-ivory-paper hover:border-gold/35"
          : "bg-white border-ivory-line text-forest shadow-card hover:shadow-card-hover hover:border-sage/50",
        className
      )}
    >
      {pos && (
        <div
          className="pointer-events-none absolute -inset-px transition-opacity duration-300"
          style={{
            background: dark
              ? `radial-gradient(360px circle at ${pos.x}px ${pos.y}px, rgba(210,183,124,0.12), transparent 65%)`
              : `radial-gradient(340px circle at ${pos.x}px ${pos.y}px, rgba(124,151,128,0.11), transparent 65%)`,
          }}
        />
      )}
      <div className="relative z-10 h-full">{children}</div>
    </div>
  );
}

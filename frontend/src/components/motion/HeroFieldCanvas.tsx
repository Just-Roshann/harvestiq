"use client";

import React, { useEffect, useRef } from "react";

/**
 * Refined 2.5D animated agricultural horizon canvas inspired directly by
 * the HARVESTIQ monogram: layered sweeping green contours, warm golden-hour
 * solar diffusion, and subtle drifting grain/data nodes.
 * Respects `prefers-reduced-motion` and degrades gracefully on low-end GPUs.
 */
export function HeroFieldCanvas({ className = "" }: { className?: string }) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let rafId = 0;
    let pointerX = 0.5;
    let pointerY = 0.45;
    let width = 0;
    let height = 0;

    const resize = () => {
      const rect = canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = Math.max(1, rect.width);
      height = Math.max(1, rect.height);
      canvas.width = width * dpr;
      canvas.height = height * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();
    window.addEventListener("resize", resize);

    const onMove = (e: PointerEvent) => {
      const rect = canvas.getBoundingClientRect();
      pointerX = (e.clientX - rect.left) / Math.max(rect.width, 1);
      pointerY = (e.clientY - rect.top) / Math.max(rect.height, 1);
    };
    window.addEventListener("pointermove", onMove, { passive: true });

    // Ambient floating pollen / market data micro-particles
    const particles = Array.from({ length: 46 }, (_, i) => ({
      x: ((i * 73) % 100) / 100,
      y: ((i * 41) % 100) / 100,
      r: 1.1 + (i % 4) * 0.55,
      speed: 0.008 + (i % 5) * 0.004,
      gold: i % 3 === 0,
      phase: i * 0.8,
    }));

    const drawRidge = (
      baseY: number,
      amp: number,
      freq: number,
      phase: number,
      fill: string,
      strokeColor: string,
      strokeWidth: number,
      parallax: number,
      t: number
    ) => {
      ctx.beginPath();
      ctx.moveTo(0, height);
      const pxShift = (pointerX - 0.5) * parallax * 42;
      const pyShift = (pointerY - 0.5) * parallax * 16;
      const step = 12;
      for (let x = 0; x <= width + step; x += step) {
        const nx = (x + pxShift) / Math.max(width, 1);
        const y =
          height * baseY +
          pyShift +
          Math.sin(nx * freq * Math.PI + phase + t) * amp +
          Math.cos(nx * (freq * 0.55) * Math.PI - phase * 0.6 + t * 0.7) * (amp * 0.45);
        ctx.lineTo(x, y);
      }
      ctx.lineTo(width, height);
      ctx.closePath();
      ctx.fillStyle = fill;
      ctx.fill();

      // Luminous topographic contour line along crest
      ctx.beginPath();
      for (let x = 0; x <= width + step; x += step) {
        const nx = (x + pxShift) / Math.max(width, 1);
        const y =
          height * baseY +
          pyShift +
          Math.sin(nx * freq * Math.PI + phase + t) * amp +
          Math.cos(nx * (freq * 0.55) * Math.PI - phase * 0.6 + t * 0.7) * (amp * 0.45);
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = strokeWidth;
      ctx.stroke();
    };

    const render = (nowMs: number) => {
      const t = reducedMotion ? 0 : nowMs * 0.00038;
      ctx.clearRect(0, 0, width, height);

      // Base warm dark forest atmospheric gradient
      const bg = ctx.createLinearGradient(0, 0, 0, height);
      bg.addColorStop(0, "#101D18");
      bg.addColorStop(0.55, "#14231E");
      bg.addColorStop(1, "#0C1612");
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, width, height);

      // Rising Harvest Gold solar glow behind the ridges (echoing the H monogram sun)
      const sunX = width * (0.52 + (pointerX - 0.5) * 0.04);
      const sunY = height * (0.56 + (pointerY - 0.5) * 0.03);
      const halo = ctx.createRadialGradient(sunX, sunY, 10, sunX, sunY, Math.max(width, height) * 0.44);
      halo.addColorStop(0, "rgba(223, 178, 92, 0.28)");
      halo.addColorStop(0.32, "rgba(210, 183, 124, 0.11)");
      halo.addColorStop(0.68, "rgba(124, 151, 128, 0.04)");
      halo.addColorStop(1, "rgba(20, 35, 30, 0)");
      ctx.fillStyle = halo;
      ctx.fillRect(0, 0, width, height);

      // Crisp subtle rising sun disc
      const sunDisc = ctx.createLinearGradient(sunX, sunY - 68, sunX, sunY + 68);
      sunDisc.addColorStop(0, "rgba(228, 186, 98, 0.48)");
      sunDisc.addColorStop(1, "rgba(210, 183, 124, 0.06)");
      ctx.beginPath();
      ctx.arc(sunX, sunY, Math.min(width, height) * 0.13, 0, Math.PI * 2);
      ctx.fillStyle = sunDisc;
      ctx.fill();

      // Layered topographic agricultural field contours (2.5D depth parallax)
      drawRidge(0.62, 34, 2.2, 0.2, "rgba(31, 56, 46, 0.55)", "rgba(124, 151, 128, 0.28)", 1.1, 0.25, t * 0.9);
      drawRidge(0.70, 30, 2.6, 1.4, "rgba(26, 48, 39, 0.72)", "rgba(210, 183, 124, 0.22)", 1.25, 0.45, t * 1.15);
      drawRidge(0.79, 26, 3.0, 2.6, "rgba(20, 38, 31, 0.88)", "rgba(98, 133, 50, 0.35)", 1.4, 0.7, t * 1.35);
      drawRidge(0.88, 20, 2.4, 3.8, "rgba(14, 27, 22, 0.96)", "rgba(210, 183, 124, 0.16)", 1.0, 1.0, t * 0.8);

      // Subtle rising market data line woven across the horizon
      ctx.beginPath();
      ctx.setLineDash([4, 6]);
      for (let i = 0; i <= 40; i++) {
        const fx = (i / 40) * width;
        const fy =
          height * (0.64 - (i / 40) * 0.22) +
          Math.sin(i * 0.45 + t * 1.8) * 14 +
          (pointerY - 0.5) * 12;
        if (i === 0) ctx.moveTo(fx, fy);
        else ctx.lineTo(fx, fy);
      }
      ctx.strokeStyle = "rgba(210, 183, 124, 0.32)";
      ctx.lineWidth = 1.25;
      ctx.stroke();
      ctx.setLineDash([]);

      // Floating warm particles
      for (const p of particles) {
        const px = ((p.x + t * p.speed * 0.3) % 1) * width;
        const py = ((p.y - t * p.speed + 10) % 1) * height;
        const pulse = 0.35 + 0.45 * Math.sin(t * 4 + p.phase);
        ctx.beginPath();
        ctx.arc(px, py, p.r, 0, Math.PI * 2);
        ctx.fillStyle = p.gold
          ? `rgba(210, 183, 124, ${pulse * 0.65})`
          : `rgba(167, 185, 169, ${pulse * 0.45})`;
        ctx.fill();
      }

      if (!reducedMotion) {
        rafId = requestAnimationFrame(render);
      }
    };

    rafId = requestAnimationFrame(render);
    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onMove);
    };
  }, []);

  return <canvas ref={canvasRef} className={`w-full h-full block ${className}`} aria-hidden="true" />;
}

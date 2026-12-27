"use client";

import React, { useEffect } from "react";
import Lenis from "lenis";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

/**
 * Synchronized Lenis + GSAP ScrollTrigger smooth scroll engine.
 * - Uses a SINGLE ticker loop (`gsap.ticker.add`) with `lagSmoothing(0)`.
 * - Publishes smoothed scroll velocity to `document.documentElement.dataset.scrollVel`
 *   so HARVESTIQ Elastic Scroll Physics react cleanly with zero duplicate RAF loops.
 * - Respects `prefers-reduced-motion` and never breaks native anchor links.
 */
export function SmoothScrollProvider({ children }: { children: React.ReactNode }) {
  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      document.documentElement.dataset.scrollVel = "0";
      return;
    }

    const lenis = new Lenis({
      duration: 1.15,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      smoothWheel: true,
      touchMultiplier: 1.4,
      infinite: false,
    });

    const onScroll = (e: Lenis) => {
      ScrollTrigger.update();
      document.documentElement.dataset.scrollVel = e.velocity.toFixed(2);
      document.documentElement.style.setProperty("--hiq-scroll-progress", e.progress.toFixed(4));
    };

    lenis.on("scroll", onScroll);

    const tickerFn = (time: number) => {
      lenis.raf(time * 1000);
    };

    gsap.ticker.add(tickerFn);
    gsap.ticker.lagSmoothing(0);

    // Expose safe reference for section jumps if needed
    (window as any).__hiqLenis = lenis;

    return () => {
      gsap.ticker.remove(tickerFn);
      lenis.destroy();
      delete (window as any).__hiqLenis;
      document.documentElement.dataset.scrollVel = "0";
    };
  }, []);

  return <>{children}</>;
}

# HARVESTIQ — UI/UX Revolution Visual QA Report

**Date:** 2026-12-26  
**Live Endpoints Verified:**
- Frontend: `http://localhost:3000` (Next.js 15 production server)
- Backend: `http://127.0.0.1:8000` (FastAPI + LangGraph 6-agent orchestrator + SQLite)

---

## 1. What Was Changed

| Pillar | Implementation |
|---|---|
| **Bundled Variable Typography** | Installed `@fontsource-variable/manrope`, `@fontsource-variable/fraunces` (with true italic axis), and `@fontsource-variable/jetbrains-mono`. Built fluid `clamp()` scale (`.type-display`, `.type-headline`, `.type-subhead`, `.type-eyebrow`) with optical sizing and tabular lining numerals. Eliminated 100% of external font network failures. |
| **8-Variant Glassmorphism System** | Created `GlassPanel.tsx` and dedicated CSS tokens (`glass-v-light-frost`, `glass-v-forest`, `glass-v-obsidian`, `glass-v-nav`, `glass-v-dashboard`, `glass-v-interactive`, `glass-v-modal`, `glass-v-chart`) with layered translucency, `backdrop-filter: blur(...) saturate(...)`, inner specular hairline highlights, subtle SVG grain, and pointer-tracking sheen over an atmospheric sage/gold backdrop. |
| **WebGL 3D Living Landscape** | Built `WebGLLivingLandscape.tsx` using **Three.js + custom GLSL vertex/fragment shaders** — terraced undulating agricultural ridges, golden sunrise sphere + Fresnel atmospheric halo, scroll-morphing market-curve ribbons, 240 floating golden grain particles, pointer camera drift, strict GPU disposal, reduced-motion static render, and CSS fallback. |
| **Lenis + GSAP ScrollTrigger + Elastic Physics** | Built `SmoothScrollProvider.tsx` syncing **Lenis** strictly onto `gsap.ticker` (`lagSmoothing(0)`, single RAF loop). Built **HARVESTIQ Elastic Scroll Physics** (`ElasticSurface`) applying velocity-driven `scaleY`/`skewY` with counter-scaled inner text so numbers never distort. Added **pinned horizontal storytelling track** (`#story`), sticky 3-strategy section (`#strategies`), and hairline `ScrollProgress`. |
| **Micro-Physics & Cursor System** | Built central motion token system (`lib/motion.ts`), `MagneticButton` (spring magnetic pull + elastic tap press), `TiltGlassCard` (3D perspective tilt + specular glare), `RevealHeading` (masked line reveals), `FinancialMetric` (animated tabular counters), shared-layout `layoutId` pills (hero scenario tabs & active sidebar nav), and desktop-only `CustomCursor` with context labels (`EXPLORE`, `OPEN`, `RUN AI`, `COMPARE`, `STAGE`). |
| **NEW Agent Command Center (`/dashboard/agents`)** | Dedicated interactive **LangGraph DAG** command screen connecting `FARM INPUT` → parallel `01 → 02`, `03`, `04` → `05 Decimal Engine` → `06 Selling Strategy` with animated dashed edges, port dots, real live SSE execution, timing badges, click-any-node structured JSON inspector, and PDF memo export. |
| **Chart Seam & Precision Fix** | Anchored the `ForecastFanChart` forecast bounds directly onto the final historical modal date (zero gap between history and forecast fan). Upgraded chart containers to `glass-v-chart` and tooltips to `glass-v-obsidian`. |

---

## 2. Multi-Viewport Visual QA Results

| Viewport | Screens Inspected | Console Errors | Failed Requests | Verdict |
|---|---|---|---|---|
| **1440 × 900** (Desktop) | Landing hero, Philosophy/Elastic cards, Pinned Horizontal Story (`#story`), Dashboard, Agent Command Center (`DAG`), Price Forecasting, Mandi Intelligence, Advisor, Market Explorer | **0** | **0** | **PASS** |
| **1366 × 768** (Laptop) | Landing hero & glass preview card | **0** | **0** | **PASS** |
| **1024 × 768** (Tablet) | Dashboard overview & responsive grid | **0** | **0** | **PASS** |
| **390 × 844** (Mobile) | Landing hero, touch-safe layout, Dashboard mobile | **0** | **0** | **PASS** |

### QA Fixes Applied During Visual Loop
1. **Agent Command Center SVG DAG**: Switched edges to exact left/right port anchors with port dots, widened nodes to `212px` so full agent names never truncate, and moved the legend cleanly below the graph.
2. **Hero Glass Preview Button**: Converted `"Run Live 6-Agent Analysis →"` to a true full-width button inside the obsidian glass preview panel.
3. **Mobile `DEMO DATA` Pill**: Added `whitespace-nowrap shrink-0` so the pill stays cleanly on a single line at `390×844`.

---

## 3. Preserved Functional Verification

- **Next.js Production Build (`npm --prefix frontend run build`)**: Clean `0` errors across all **13 routes**.
- **Frontend Unit Tests (`npm --prefix frontend run test`)**: **4/4 passed** (Vitest).
- **Backend Pytest Suite**: **12/12 passed** (financial Decimal math, forecasting, LangGraph 6-agent orchestration, API, PDF report).
- **Live Backend Health**: `http://127.0.0.1:8000/api/health` → `200 OK`, 5 crops, 18 mandis.

---

## 4. Remaining Limitations

- Market prices remain in clearly labelled **`DEMO DATA MODE`** until `DATA_GOV_IN_API_KEY` is configured.
- AI narrative synthesis remains in **`deterministic_demo`** local fallback mode until `GEMINI_API_KEY` is added to `.env`.
- On low-power/no-WebGL environments or when `prefers-reduced-motion` is enabled, the hero automatically renders a calm static atmospheric gradient fallback with zero elastic stretch or custom cursor.

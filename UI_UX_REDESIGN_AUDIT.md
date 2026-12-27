# HARVESTIQ — UI/UX Redesign Audit (`BEFORE` State)

**Date:** 2026-12-26  
**Scope:** Complete visual, typographic, glassmorphism, motion physics, WebGL, and interaction audit of all existing HARVESTIQ routes prior to the UI/UX Revolution reconstruction.  
**Evidence:** Before screenshots captured at `1440×900` and `390×844` across `/`, `/dashboard`, `/dashboard/mandis`, `/dashboard/advisor`, `/dashboard/forecast`, `/dashboard/calculator`, and `/dashboard/explorer`.

---

## 1. Critical Weaknesses Identified

| Area | Current State (`BEFORE`) | Severity | Redesign Decision |
|---|---|---|---|
| **Typography** | Google Fonts stylesheet failed offline in the sandbox, falling back to generic `Georgia` / `Segoe UI` / system mono. Fluid `clamp()` display scale and optical tracking are absent. | **Critical** | Bundle real **self-hosted variable fonts** (`@fontsource-variable/manrope`, `@fontsource-variable/fraunces`, `@fontsource-variable/jetbrains-mono`) locally. Build an explicit editorial typography scale (`display`, `headline`, `subhead`, `body`, `caption`, `numeric`) using `clamp()` and tabular numerals. |
| **Glassmorphism** | Dashboard cards are opaque flat `bg-white` rectangles; navbar and hero preview card lack layered tinting, specular inner highlights, subtle noise grain, or pointer-reactive sheen. | **Critical** | Build an **8-variant Glassmorphism Surface System** (`GlassPanel.tsx` + CSS tokens): `light-frost`, `forest-glass`, `obsidian-dark`, `nav-float`, `dashboard-elevated`, `interactive-hover`, `modal-glass`, and `chart-glass` with atmospheric depth orbs behind dashboard/landing canvases so glass visibly refracts color. |
| **Scroll Physics** | Only native browser scroll with basic Framer Motion `whileInView` fade-ups. Zero smooth inertia, zero elastic velocity stretch, zero pinned storytelling, zero horizontal track. | **Critical** | Integrate **Lenis** synchronized 1:1 with **GSAP ScrollTrigger** (`autoRaf: false`, `gsap.ticker.lagSmoothing(0)`). Add **HARVESTIQ Elastic Scroll Physics** (velocity-driven `scaleY` + `skewY` with counter-scaled inner text + damped spring settle), a **pinned horizontal storytelling track**, **sticky strategy stack**, and a hairline **ScrollProgress** indicator. |
| **Micro-Physics & Cursor** | Buttons use CSS hover color swaps only. No spring press physics, no magnetic hover pull, no perspective tilt, no desktop trailing custom cursor. | **High** | Create central motion tokens (`lib/motion.ts`: `INSTANT`, `REFINED`, `SPRING`, `CINEMATIC`, `SCROLL_LINKED`), `MagneticButton`, `TiltGlassCard`, `ElasticSurface`, `RevealHeading`, `FinancialMetric` animated counters, and a desktop-only **CustomCursor** with context labels (`EXPLORE`, `RUN AI`, `COMPARE`). |
| **WebGL Signature Visual** | Hero renders a simple 2D `<canvas>` sine wave. No true 3D depth, GLSL shader contour shading, Fresnel sunrise glow, or scroll-linked transition from agricultural field to market curves. | **High** | Build **`WebGLLivingLandscape.tsx`** using **Three.js + custom GLSL vertex/fragment shaders** — undulating terraced terrain, golden-hour sunrise Fresnel bloom, floating instanced grain particles, scroll-morphing market data ribbons, pointer camera drift, strict GPU disposal, and graceful static/2D fallback. |
| **Agent Command Center** | 6-agent execution appears only inside the Advisor result panel. No dedicated graph-based Agent Command Center visualizing live LangGraph topology and node-to-node handoffs. | **High** | Add **`/dashboard/agents`** — a dedicated interactive **Agent Command Center** with connected animated DAG nodes, live SSE execution replay/run trigger, edge data-handoff pulses, execution duration metrics, and expandable tool/JSON output drawer. |
| **Chart Seam & Polish** | Forecast fan chart had a visual discontinuity between the last historical observation and the first forecast point; default Recharts entry animations caused mid-draw blank gaps during inspection. | **Medium** | Anchor forecast `upper`/`lower`/`expected` series directly onto the final historical date for a continuous seamless fan chart, add custom refined glass tooltips, and tune crisp Recharts animation timing. |
| **Mobile Experience** | Hero headline and stats stack nicely, but lacked subtle glass surface rhythm, scroll progress indicator, and touch-safe fallbacks for magnetic/cursor effects. | **Medium** | Ensure all pointer/cursor/magnetic effects automatically disable on coarse touch pointers; optimize mobile spacing, bottom-safe drawers, and responsive `clamp()` display scale. |

---

## 2. Preserved Guarantees (Zero Regressions)

- All **6 real LangGraph AI agents** (`backend/app/agents/`) and `POST /api/analysis/stream` SSE workflow remain completely intact.
- Deterministic **Python `Decimal` financial calculation engine** remains untouched as the single source of truth.
- All **15 SQLAlchemy tables**, seeded datasets, **ReportLab PDF generator**, CSV export, and **optional Gemini / Agmarknet adapters** remain operational.
- Official approved **HARVESTIQ brand logo** assets (`frontend/public/brand/`) are preserved faithfully across every header, sidebar, footer, and report.

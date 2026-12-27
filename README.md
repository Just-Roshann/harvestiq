<p align="center">
  <img src="frontend/public/brand/harvestiq-logo-light.png" alt="HARVESTIQ — Agricultural Market Intelligence" width="460" />
</p>

<h3 align="center">Smarter Markets. Better Harvests. Higher Returns.</h3>

<p align="center">
  <strong>An Agentic AI-Powered Agricultural Market Intelligence, Price Forecasting &amp; Farmer Selling Decision Platform</strong><br/>
  Built for Capstone <strong>Problem Statement 12</strong> — Agriculture / AgriTech / Agri-FinTech
</p>

<p align="center">
  <a href="https://harvestiq-nine.vercel.app"><strong>Live Production App</strong></a> ·
  <a href="https://harvestiq-nine.vercel.app/dashboard/agents"><strong>Agent Command Center</strong></a> ·
  <a href="https://harvestiq-nine.vercel.app/api/health"><strong>Live API Health</strong></a> ·
  <a href="docs/sample_report.pdf"><strong>Sample PDF Report</strong></a>
</p>

<p align="center">
  <code>Next.js 15</code> &nbsp;·&nbsp;
  <code>TypeScript</code> &nbsp;·&nbsp;
  <code>FastAPI</code> &nbsp;·&nbsp;
  <code>Python 3.12+</code> &nbsp;·&nbsp;
  <code>LangGraph (6 AI Agents)</code> &nbsp;·&nbsp;
  <code>TF-IDF RAG</code> &nbsp;·&nbsp;
  <code>Alembic + PostgreSQL Ready</code> &nbsp;·&nbsp;
  <code>Three.js GLSL</code> &nbsp;·&nbsp;
  <code>Vercel Services</code>
</p>

---

## Live Preview & Screenshots

> **Public HTTPS Deployment:** [https://harvestiq-nine.vercel.app](https://harvestiq-nine.vercel.app)  
> *(Currently running in clearly labelled **DEMO DATA MODE** with full live backend orchestration — zero setup required for evaluators.)*

| Landing Hero (WebGL Living Landscape) | Overview Dashboard |
| :---: | :---: |
| ![HARVESTIQ Landing Page](docs/screenshots/landing.png) | ![HARVESTIQ Dashboard](docs/screenshots/dashboard.png) |

| Agent Command Center (Live LangGraph DAG) | Price Forecasting (Seamless Fan Chart) | Mobile (390×844) |
| :---: | :---: | :---: |
| ![Agent Command Center](docs/screenshots/agents.png) | ![Price Forecasting](docs/screenshots/forecast.png) | ![Mobile Landing](docs/screenshots/mobile.png) |

---

## Project Overview

**HARVESTIQ** empowers farmers, Farmer Producer Organizations (FPOs), and agricultural advisors to make transparent, economically informed post-harvest selling decisions. Rather than stopping at displaying raw mandi prices, HARVESTIQ orchestrates **six specialized AI agents** alongside a **deterministic Python `Decimal` financial engine** to compare real net returns after transportation, tolls, loading/unloading, statutory fees, storage costs, spoilage loss, and market uncertainty.

### Original Problem Statement (Problem Statement 12)
> **AI-Based Mandi Price Intelligence & Farmer Selling Decision Platform**  
> Farmers must decide whether harvested produce should be **sold immediately**, **stored temporarily**, or **transported to another market**. Poor visibility into mandi prices, logistics costs, storage costs, and spoilage risk reduces profitability. Build an Agentic AI decision-support platform capable of comparing selling strategies and evaluating expected returns, costs, and risks.

### Our Core USP
> **"We do not simply show farmers where the price is higher. We help them understand where their net return may be better after considering selling costs and risks."**

In the platform's verified 100-quintal **Wheat (Indore → Azadpur)** demo analysis:
- Azadpur Mandi quotes **₹3,034/qtl** (`+₹428/qtl` higher than Indore's `₹2,606/qtl`), which looks attractive on a plain price app.
- HARVESTIQ computes `868.9 km` heavy-truck freight + tolls + unloading (`₹54,724`), proving Azadpur drops to **₹2,34,567** (**Rank #3 — ₹12,434 worse** than selling locally).
- **Store 30 Days & Sell (Indore dry warehouse)** ranks **#1** at **₹2,54,393** projected net (`+₹7,392` vs immediate local sale at `₹2,47,001`), even after storage fees and `0.85%` deterioration loss.

*(All figures are decision-support estimates under documented assumptions — HARVESTIQ never promises guaranteed profits.)*

---

## Six AI Agents

| # | Agent | Role | Responsibilities & Tools |
|---|---|---|---|
| **01** | **Mandi Price Intelligence Agent** | Market Data Specialist | Retrieves & compares min/modal/max prices across 18 APMC mandis via central `ProviderRegistry` (strict `LIVE`/`DEMO` isolation), detects spreads, checks freshness, flags missing data. Tools: `data.gov.in` adapter, `CEDA` adapter, `CommodityPriceDB`, Demo Provider. |
| **02** | **Price Forecasting Agent** | Time-Series Specialist | Forecasting v2.0: projects horizon price bands via central `ProviderRegistry` using strict chronological holdout (`MAE`, `RMSE`, `MAPE`, `WAPE`) benchmarked against Naive Last-Value & 7-day Seasonal Naive baselines, recording full source/history lineage. |
| **03** | **Logistics Cost Agent** | Transport Economics | Computes distance, vehicle capacity tiers, trip count, freight, tolls, and unloading charges. Tools: OpenStreetMap OSRM + `Haversine × 1.28` road-factor fallback, custom quotes. |
| **04** | **Storage Risk Agent** | Post-Harvest Specialist | Evaluates pro-rated storage costs, shelf-life limits, deterioration loss rates, ambient climate exposure, and attaches grounded **RAG citations** from 5 official post-harvest sources (WDRA/FAO, ICAR, DMI, NHB). Tools: WDRA-benchmarked tables, Open-Meteo API, TF-IDF cosine retriever. |
| **05** | **Profitability Analysis Agent** | Financial Modelling | Executes exact Python `Decimal` math for all three strategies (zero spoilage double-counting, zero LLM arithmetic), downside/base/upside scenarios, and consistency auditing. |
| **06** | **Selling Strategy Agent** | Decision Synthesis | Ranks alternatives by net return, risk tolerance, and evidence quality; generates explainable English/Hindi rationale & checklist requiring farmer confirmation. Tools: `google-genai` SDK + deterministic fallback. |

---

## System Architecture

```mermaid
flowchart TD
    UI["Next.js 15 Frontend<br/>(WebGL · Glassmorphism · Lenis + GSAP · Recharts)"]
    API["FastAPI Backend + SSE Streaming<br/>(/api/analysis/stream · /api/prices · /api/forecast · PDF/CSV)"]
    VAL["Input Validation & Unit Conversion<br/>(quintal / kg / metric_ton)"]

    subgraph ORCH["HARVESTIQ AI Orchestrator (LangGraph StateGraph)"]
        direction TB
        A1["Agent 01: Mandi Price Intelligence"]
        A2["Agent 02: Price Forecasting"]
        A3["Agent 03: Logistics Cost"]
        A4["Agent 04: Storage Risk"]
        A5["Agent 05: Profitability Analysis<br/>(Deterministic Decimal Engine)"]
        A6["Agent 06: Selling Strategy<br/>(Gemini SDK / Local Fallback)"]
        AUD["Arithmetic & Consistency Audit"]
    end

    DATA["Modular Data Providers<br/>(Demo DB · Agmarknet · OSRM · Open-Meteo · Storage Tables)"]
    DB[("SQLAlchemy / SQLite (Local)<br/>/tmp SQLite or PostgreSQL (Prod)")]
    PDF["ReportLab PDF Decision Memo"]

    UI <-->|"JSON & Live SSE Events"| API
    API --> VAL
    VAL --> A1
    VAL --> A3
    VAL --> A4
    A1 --> A2
    A2 --> A5
    A3 --> A5
    A4 --> A5
    A5 --> A6
    A6 --> AUD
    A1 -.-> DATA
    A3 -.-> DATA
    A4 -.-> DATA
    AUD --> DB
    DB --> PDF
    AUD -->|"Ranked Recommendation"| API
```

---

## Implemented Features & Routes

- **Landing Experience (`/`)** — Three.js + custom GLSL **WebGL Living Landscape** hero, obsidian glass scenario switcher, kinetic commodity marquee, **Elastic Scroll Physics**, GSAP ScrollTrigger **pinned horizontal storytelling track**, sticky 3-strategy stack, 6-agent Bento grid, animated FAQ, and responsive dark-forest footer.
- **Overview Dashboard (`/dashboard`)** — Glassmorphic KPIs, 3D-tilt commodity snapshot cards, 90-day price trend chart, latest orchestrator decision, top quotes table, and recent history.
- **Agent Command Center (`/dashboard/agents`)** — Interactive SVG **LangGraph DAG** showing parallel branches, port-to-port animated edges, live SSE status/timings, and click-any-node JSON/tool inspector.
- **AI Selling Advisor (`/dashboard/advisor`)** — 7-step guided wizard, live SSE execution progress, downside/base/upside scenario charts, expense stack chart, farmer confirmation gate, and PDF memo export.
- **Mandi Intelligence (`/dashboard/mandis`)** — Search, crop & state filters, min/modal/max comparisons, 90-day price history drawer, and CSV export.
- **Price Forecasting (`/dashboard/forecast`)** — Seamless bridged historical-to-forecast fan chart, 15–90 day horizons, backtest MAE/RMSE/MAPE vs naive baseline, and explicit limitations.
- **Profit Calculator (`/dashboard/calculator`)** — Interactive deterministic simulator across all three strategies with instant sensitivity controls and unit conversions.
- **Market Explorer (`/dashboard/explorer`)** — Lat/lon-projected India APMC mandi map with interactive route arc, distance/time estimates, vehicle tiering, and net corridor edge math.
- **Decision History (`/dashboard/history`)** — Reopen saved analyses, check confirmation status, delete entries, and download PDF reports.
- **Settings & Diagnostics (`/dashboard/settings`)** — English/Hindi (`EN / हिं`) toggle, unit defaults, live Gemini/data-provider diagnostics, and `.env` reload endpoint.
- **Command Palette (`Ctrl + K` / `Cmd + K`)** — Instant keyboard navigation across modules and quick crop analyses.

---

## Technology Stack

- **Frontend:** Next.js 15, React 19, TypeScript, Tailwind CSS, Framer Motion, GSAP ScrollTrigger, Lenis, Three.js (custom GLSL shaders), Recharts, Lucide Icons, self-hosted variable fonts (`Manrope`, `Fraunces`, `JetBrains Mono`), Vitest.
- **Backend:** Python 3.12/3.13, FastAPI, Pydantic v2, SQLAlchemy 2.0, LangGraph, `google-genai` (official Google Gemini SDK), scikit-learn, NumPy, ReportLab (PDF), Pillow, HTTPX, Pytest.
- **Database:** SQLAlchemy 2.0 + Alembic migrations (`0001_initial_schema.py`), SQLite (local/WAL mode) with managed PostgreSQL serverless `NullPool` support via `DATABASE_URL`.
- **Security & RAG:** HMAC-SHA256 signed `HttpOnly`/`Secure`/`SameSite=Lax` `hiq_session` cookies, ownership-checked confirmation/deletion, `X-Admin-Token`-locked admin endpoints, CSRF origin validation, rate limiting, audit logs, and an L2-normalized TF-IDF cosine vector retriever indexing 5 curated post-harvest manuals (`backend/knowledge_corpus/`).
- **Deployment:** Vercel Services (`vercel.json`) serving `frontend/` + `backend/vercel_entry.py` under one HTTPS domain (latest verified deployment: `DEaEnppZFoFF2cxYtTtEvtPraqwa`).

---

## Repository Structure

```text
harvestiq/
├── frontend/                   # Next.js 15 App Router UI, motion, WebGL & charts
│   ├── public/brand/           # Approved HARVESTIQ derived logo assets & favicon
│   └── src/
│       ├── app/                # Landing page & all 9 dashboard routes
│       ├── components/         # GlassPanel, WebGLLivingLandscape, Charts, Map, Motion
│       └── lib/                # API client, SSE reader, i18n (EN/HI), motion tokens, utils
├── backend/                    # FastAPI + LangGraph 6-agent backend
│   ├── app/
│   │   ├── agents/             # All 6 specialized AI agents + LangGraph orchestrator
│   │   ├── providers/          # Demo, data.gov.in, OSRM, Open-Meteo, Storage & Gemini adapters
│   │   ├── services/           # Decimal financial engine, forecasting & ReportLab PDF generator
│   │   ├── config.py           # Backend-only env configuration (serverless-aware)
│   │   ├── database.py         # SQLAlchemy engine & session management
│   │   ├── models.py           # 15 normalized ORM tables
│   │   ├── schemas.py          # Typed Pydantic v2 request/response models
│   │   ├── seed.py             # Offline-first labelled DEMO dataset seeder
│   │   └── main.py             # FastAPI routes, SSE stream & PDF/CSV exports
│   ├── assets/                 # Official logo embedded in PDF reports
│   ├── tests/                  # Pytest suite (financial engine, forecasting, agents, API)
│   ├── requirements.txt        # Slim production Python dependencies
│   └── vercel_entry.py         # Vercel Python Services entrypoint
├── docs/
│   ├── sample_report.pdf       # Generated 100-qtl Wheat decision report
│   └── screenshots/            # Live application screenshots
├── scripts/
│   ├── generate_brand_assets.py
│   └── start.ps1               # Local Windows launcher
├── .env.example                # Safe placeholder environment template
├── .gitignore
├── .vercelignore
├── vercel.json                 # Vercel Services production config
├── UI_UX_REDESIGN_AUDIT.md
├── UI_UX_QA_REPORT.md
└── README.md
```

---

## Local Installation & Running

### Prerequisites
- **Python 3.11+** (tested on Python 3.13)
- **Node.js 20+** and **npm**

### Quick Start (Windows PowerShell)
```powershell
git clone https://github.com/Just-Roshann/harvestiq.git
cd harvestiq
npm run dev
```
This runs [scripts/start.ps1](scripts/start.ps1) and launches:
- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:8000
- **OpenAPI Docs:** http://localhost:8000/api/docs

### Manual Setup (Two Terminals)

**Backend:**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

**Frontend:**
```powershell
cd frontend
npm install
npm run dev
```

### Running Tests
```powershell
# Backend (27/27 tests — unit, lineage, RAG, security & 10 realistic scenarios)
npm run test:backend

# Frontend (4/4 tests)
npm run test:frontend

# Production build (13/13 static routes)
npm run build
```

---

## Environment Setup

Copy `.env.example` to `.env` for local overrides (never commit `.env` or real keys):

```env
# Optional: Live Gemini qualitative strategy explanations (backend only)
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash

# Optional: Live Open Government Data India (Agmarknet) mandi prices
DATA_GOV_IN_API_KEY=
DATA_GOV_IN_RESOURCE_ID=9ef84268-d588-465a-a308-a864a43d0070

# Optional: CEDA Agri Market Data API (Ashoka University — non-commercial attribution required)
CEDA_API_KEY=

# Security (backend only — never expose to frontend)
SESSION_SECRET=
ADMIN_API_KEY=

# Operating mode: "demo" (offline-first) or "live"
DATA_MODE=demo

# Optional: Managed PostgreSQL URL for persistent production storage
DATABASE_URL=sqlite:///./harvestiq.db
```

---

## Demo Data, Transparency & Limitations

- **DEMO DATA MODE:** Ships with 180 days of clearly labelled simulated history across **5 commodities** (Wheat, Soybean, Mustard, Onion, Tomato) and **18 Indian APMC mandis**. Demo prices are never presented as live auction rates.
- **External Providers:** OpenStreetMap OSRM and Open-Meteo adapters fall back transparently to `Haversine × 1.28` road factor and seasonal norms when offline.
- **AI & Math Separation:** Gemini is never asked to invent numbers; all currency values come strictly from the deterministic `Decimal` engine.
- **Serverless SQLite Note:** On Vercel's default deployment without a managed PostgreSQL `DATABASE_URL`, `/tmp/harvestiq.db` is ephemeral per serverless instance and re-seeds automatically on cold start (so cross-instance reads of a newly seeded analysis ID can occasionally return `404` until `DATABASE_URL` is configured). Alembic migrations and `NullPool` PostgreSQL pooling are already wired.
- **Compliance & Architecture Docs:** See `docs/COMPLIANCE_REMEDIATION_PLAN.md`, `docs/DATA_SOURCE_REGISTER.md`, `docs/ARCHITECTURE.md`, `docs/COMPLIANCE_MATRIX.md`, `docs/TEST_EXECUTION_REPORT.md`, and `tests/TEST_SCENARIOS.md`.
- **No Profit Guarantees:** Forecast intervals reflect historical statistical uncertainty and cannot predict sudden policy interventions or extreme weather shocks.

---

## Credits

**Created and Developed by Roshan**  
*Built as an Agentic AI Capstone Project.*

---

<p align="center">
  <strong>HARVESTIQ</strong><br/>
  Smarter Markets. Better Harvests. Higher Returns.<br/>
  <em>Created by Roshan.</em>
</p>

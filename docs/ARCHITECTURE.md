# HARVESTIQ — System Architecture

## 1. High-Level Overview

HARVESTIQ is organized around a strict separation between:
- **Presentation Layer (`frontend/`)**: Next.js 15 App Router, React 19, TypeScript, Tailwind CSS, Framer Motion, GSAP ScrollTrigger, Lenis, Three.js GLSL WebGL, Recharts, self-hosted variable fonts.
- **API & Security Layer (`backend/app/main.py`, `backend/app/security.py`)**: FastAPI, signed HttpOnly HMAC-SHA256 sessions, analysis ownership checks, admin `X-Admin-Token` RBAC, CSRF `Origin` validation, rate limiting, and structured `AuditLog` persistence.
- **Multi-Agent Orchestrator (`backend/app/agents/orchestrator.py`)**: LangGraph `StateGraph` coordinating six specialized agents with parallel branches, validation checkpoints, SSE live streaming, and consistency auditing.
- **Central Provider Registry (`backend/app/providers/registry.py`)**: Single source of truth enforcing strict `LIVE` vs `DEMO` data-mode isolation across both `MandiPriceIntelligenceAgent` and `PriceForecastingAgent`.
- **Deterministic Financial Engine (`backend/app/services/financial_engine.py`)**: Python `Decimal` arithmetic (`ROUND_HALF_UP`), zero LLM math, zero spoilage double-counting, unit conversions (`quintal`/`kg`/`metric_ton`), downside/base/upside stress scenarios.
- **Domain RAG Engine (`backend/app/rag/retriever.py`)**: Curated FAO/ICAR/WDRA/NHB/DMI storage knowledge base indexed with L2-normalized TF-IDF cosine similarity (`pgvector`-ready schema via `KnowledgeDocument` / `KnowledgeChunk`).
- **Persistence Layer (`backend/app/database.py`, `backend/alembic/`)**: SQLAlchemy 2.0 ORM (18 tables including `AuditLog`, `KnowledgeDocument`, `KnowledgeChunk`) with Alembic migrations, PostgreSQL serverless `NullPool` support, and local SQLite support.

## 2. Multi-Agent Workflow (LangGraph `StateGraph`)

```mermaid
flowchart TD
    IN["Farmer Input + Signed Session"] --> VAL["Input & Unit Validation"]
    VAL -->|invalid| ERR["Structured 400/422 Rejection"]
    VAL -->|valid| REG["ProviderRegistry (Strict LIVE/DEMO Mode)"]
    REG --> A1["Agent 01: Mandi Price Intelligence<br/>+ MarketRecordValidator"]
    REG --> A3["Agent 03: Logistics Cost<br/>(OSRM / Haversine + Freight Table)"]
    REG --> A4["Agent 04: Storage Risk<br/>(Open-Meteo + Domain RAG Retriever)"]
    A1 --> A2["Agent 02: Price Forecasting v2.0<br/>(Same-Lineage Chronological Split)"]
    A2 --> A5["Agent 05: Profitability Analysis<br/>(Deterministic Decimal Engine)"]
    A3 --> A5
    A4 --> A5
    A5 --> A6["Agent 06: Selling Strategy<br/>(Risk Filter + Gemini/Local Fallback)"]
    A6 --> GATE["Readiness & Consistency Audit"]
    GATE --> DB[("PostgreSQL / SQLite + AuditLog")]
    DB --> HITL["Human-in-the-Loop Confirmation<br/>(Owner Session Required)"]
```

## 3. Data-Mode Consistency Guarantee

- `DATA_MODE=demo`: Both Agent 01 and Agent 02 pull exclusively from `DemoMandiPriceProvider` and explicitly label every output `DEMO`.
- `DATA_MODE=live`: Both Agent 01 and Agent 02 pull exclusively from live providers (`DataGovInMandiProvider` or `CEDAProvider`) and `data_mode='live'` ingested DB history. If live history is absent or insufficient, forecasting reports `insufficient_history` / `missing` instead of silently mixing demo history!

## 4. Serverless Production Architecture (Vercel Services)

- **`frontend/`**: Next.js 15 static/SSR deployment.
- **`backend/`**: Python 3.12 serverless service via `backend/vercel_entry.py`, routed at `/api/*` under the same HTTPS origin (`https://harvestiq-nine.vercel.app`).
- **Database Note**: Configure `DATABASE_URL` (e.g., Neon or Supabase free PostgreSQL pooler URL) in Vercel Environment Variables for cross-instance persistence. Without `DATABASE_URL`, serverless falls back to ephemeral `/tmp/harvestiq.db`.

"""HARVESTIQ FastAPI Backend Application.

Provides typed REST APIs, Server-Sent Events (SSE) for real-time 6-agent LangGraph
execution, deterministic financial calculation, time-series forecasting, and PDF reporting.
"""
from __future__ import annotations

import csv
import io
import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload

from app.agents.orchestrator import execute_analysis, stream_analysis_events
from app.config import get_settings, reload_settings
from app.database import SessionLocal, describe_database, get_db, init_db
from app.models import (
    ApplicationSetting,
    AuditLog,
    Crop,
    DataSource,
    Mandi,
    SavedReport,
    SellingAnalysis,
    StorageAssumption,
)
from app.providers.gemini_provider import gemini_provider
from app.providers.osm_routing_provider import OSMRoutingProvider
from app.providers.registry import ProviderRegistry
from app.rag.retriever import ingest_knowledge_corpus, list_indexed_documents, retrieve_storage_guidance
from app.security import (
    attach_session_cookie,
    check_rate_limit,
    create_session_token,
    get_optional_session,
    is_admin_authorized,
    record_audit_log,
    require_admin,
    require_session,
    verify_origin_if_cookie,
)
from app.schemas import (
    AIStatusOut,
    AnalysisDetailOut,
    AnalysisRequest,
    AnalysisSummaryOut,
    CommodityPriceOut,
    CropOut,
    DataSourceStatusOut,
    ForecastRequest,
    ForecastResponse,
    HistoricalPointOut,
    HistoricalSeriesOut,
    MandiOut,
    ProfitCalculationRequest,
    ProfitCalculationResponse,
    RouteEstimateRequest,
    SettingsUpdateRequest,
)
from app.seed import seed_database
from app.services.financial_engine import calculate_strategies
from app.services.forecasting import generate_price_forecast
from app.services.report_generator import build_analysis_pdf


import threading

_init_lock = threading.Lock()
_initialized = False


def ensure_initialized() -> None:
    """Idempotently create tables, seed demo data, and ensure one sample analysis exists."""
    global _initialized
    if _initialized:
        return
    with _init_lock:
        if _initialized:
            return
        init_db()
        with SessionLocal() as db:
            seed_database(db)
            ingest_knowledge_corpus(db)
            if db.query(SellingAnalysis).count() == 0:
                try:
                    execute_analysis(
                        {
                            "crop_code": "wheat",
                            "quantity": 100.0,
                            "unit": "quintal",
                            "origin_location": "Sanwer, Indore District, MP",
                            "local_mandi_code": "indore",
                            "destination_mandi_code": "azadpur",
                            "storage_days": 30,
                            "storage_type": "warehouse",
                            "risk_tolerance": "balanced",
                            "language": "en",
                        },
                        db_factory=SessionLocal,
                    )
                except Exception:
                    pass
        _initialized = True


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_initialized()
    yield


settings = get_settings()
app = FastAPI(
    title="HARVESTIQ API",
    description="Agentic AI Agricultural Market Intelligence & Farmer Selling Decision Platform (Problem Statement 12).",
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.environment == "production" else settings.cors_origin_list,
    allow_credentials=False if settings.environment == "production" else True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    ensure_initialized()
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


def _serialize_analysis(record: SellingAnalysis, caller_session_id: Optional[str] = None) -> Dict[str, Any]:
    is_owner = bool(caller_session_id and record.owner_session_id and caller_session_id == record.owner_session_id)
    return {
        "analysis_uid": record.analysis_uid,
        "crop_code": record.crop_code,
        "crop_name": record.crop_name,
        "quantity_quintals": record.quantity_quintals,
        "origin_location": record.origin_location,
        "local_mandi_code": record.local_mandi_code,
        "destination_mandi_code": record.destination_mandi_code,
        "storage_days": record.storage_days,
        "storage_type": record.storage_type,
        "data_mode": record.data_mode,
        "ai_provider": record.ai_provider,
        "status": record.status,
        "recommended_strategy": record.recommended_strategy,
        "recommended_net_return_inr": record.recommended_net_return_inr,
        "evidence_quality": record.evidence_quality,
        "farmer_confirmed": record.farmer_confirmed,
        "confirmed_at": record.confirmed_at,
        "confirmed_by": record.confirmed_by,
        "is_owner": is_owner,
        "request_payload": record.request_payload or {},
        "recommendation_payload": record.recommendation_payload,
        "warnings_json": record.warnings_json or [],
        "created_at": record.created_at,
        "completed_at": record.completed_at,
        "strategies": [
            {
                "strategy_key": s.strategy_key,
                "label": s.label,
                "rank": s.rank,
                "market_name": s.market_name,
                "effective_quantity_quintals": s.effective_quantity_quintals,
                "expected_price_per_quintal": s.expected_price_per_quintal,
                "gross_revenue_inr": s.gross_revenue_inr,
                "total_expenses_inr": s.total_expenses_inr,
                "net_return_inr": s.net_return_inr,
                "downside_net_return_inr": s.downside_net_return_inr,
                "upside_net_return_inr": s.upside_net_return_inr,
                "risk_level": s.risk_level,
                "breakdown_json": s.breakdown_json or {},
                "assumptions_json": s.assumptions_json or [],
            }
            for s in sorted(record.strategies, key=lambda x: x.rank)
        ],
        "agent_logs": [
            {
                "agent_id": l.agent_id,
                "agent_name": l.agent_name,
                "step_order": l.step_order,
                "status": l.status,
                "task_description": l.task_description,
                "summary": l.summary,
                "started_at": l.started_at,
                "completed_at": l.completed_at,
                "duration_ms": l.duration_ms,
                "tools_used_json": l.tools_used_json or [],
                "output_json": l.output_json or {},
                "warnings_json": l.warnings_json or [],
                "error_message": l.error_message,
            }
            for l in sorted(record.agent_logs, key=lambda x: x.step_order)
        ],
    }


def _get_analysis_or_404(db: Session, analysis_uid: str) -> SellingAnalysis:
    rec = (
        db.query(SellingAnalysis)
        .options(joinedload(SellingAnalysis.strategies), joinedload(SellingAnalysis.agent_logs))
        .filter(SellingAnalysis.analysis_uid == analysis_uid)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail=f"Analysis '{analysis_uid}' not found.")
    return rec


# --- Health & Status ---

@app.get("/api/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    s = get_settings()
    crop_count = db.query(Crop).count()
    mandi_count = db.query(Mandi).count()
    return {
        "status": "ok",
        "service": s.app_name,
        "version": s.app_version,
        "data_mode": s.clean_data_mode,
        "gemini_configured": s.gemini_configured,
        "datagovin_configured": s.datagovin_configured,
        "crops_loaded": crop_count,
        "mandis_loaded": mandi_count,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/ai/status", response_model=AIStatusOut, tags=["System"])
def get_ai_status():
    return gemini_provider.get_status()


@app.post("/api/ai/reload", response_model=AIStatusOut, tags=["System"])
def reload_ai_provider():
    reload_settings()
    return gemini_provider.get_status()


@app.get("/api/data-sources/status", response_model=List[DataSourceStatusOut], tags=["System"])
def get_data_sources_status(db: Session = Depends(get_db)):
    s = get_settings()
    rows = db.query(DataSource).order_by(DataSource.category.asc(), DataSource.id.asc()).all()
    result = []
    for r in rows:
        mode = r.mode
        status = r.status
        if r.key == "google_gemini":
            mode = "live" if s.gemini_configured else "demo"
            status = "operational" if s.gemini_configured else "needs_key"
        elif r.key == "datagovin_agmarknet":
            mode = "live" if (s.datagovin_configured and s.data_mode == "live") else "demo"
            status = "operational" if s.datagovin_configured else "ready_when_keyed"
        result.append(
            DataSourceStatusOut(
                key=r.key,
                name=r.name,
                category=r.category,
                mode=mode,
                status=status,
                last_checked_at=r.last_checked_at,
                last_updated_at=r.last_updated_at,
                notes=r.notes,
            )
        )
    return result


# --- Reference & Market Intelligence ---

@app.get("/api/commodities", response_model=List[CropOut], tags=["Markets"])
def list_commodities(db: Session = Depends(get_db)):
    return db.query(Crop).order_by(Crop.id.asc()).all()


@app.get("/api/markets", response_model=List[MandiOut], tags=["Markets"])
def list_markets(state: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Mandi)
    if state:
        q = q.filter(Mandi.state.ilike(f"%{state}%"))
    return q.order_by(Mandi.state.asc(), Mandi.name.asc()).all()


@app.get("/api/storage-options", tags=["Markets"])
def list_storage_options(crop_code: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(StorageAssumption).join(Crop, StorageAssumption.crop_id == Crop.id).options(joinedload(StorageAssumption.crop))
    if crop_code:
        q = q.filter(Crop.code == crop_code.lower())
    rows = q.all()
    return [
        {
            "crop_code": r.crop.code,
            "crop_name": r.crop.name,
            "storage_type": r.storage_type,
            "cost_per_quintal_per_month_inr": r.cost_per_quintal_per_month_inr,
            "base_loss_rate_per_30d": r.base_loss_rate_per_30d,
            "ideal_temp_c": r.ideal_temp_c,
            "ideal_humidity_pct": r.ideal_humidity_pct,
            "max_recommended_days": r.max_recommended_days,
            "reference_note": r.reference_note,
        }
        for r in rows
    ]


# --- Session Auth, Data Status & RAG Knowledge ---

@app.get("/api/auth/session", tags=["Security"])
def issue_or_get_session(request: Request, response: Response):
    """Issue a cryptographically signed HttpOnly session cookie for ownership-scoped actions."""
    sid, _err = get_optional_session(request)
    if not sid:
        sid, token, _exp = create_session_token()
        attach_session_cookie(response, token)
    return {"authenticated": True, "session_id": sid, "role": "farmer_session"}


@app.get("/api/data/status", tags=["System"])
def get_data_status(db: Session = Depends(get_db)):
    """Transparent lineage, freshness, database engine, and RAG index diagnostics."""
    s = get_settings()
    lineage = ProviderRegistry.describe_lineage(s.clean_data_mode)
    docs = list_indexed_documents(db)
    return {
        "data_mode": lineage["data_mode"],
        "report_label": "LATEST AVAILABLE MARKET REPORT" if lineage["data_mode"] == "live" else "SIMULATED DEMO REFERENCE",
        "source_id": lineage["source_id"],
        "source_name": lineage["source_name"],
        "source_url": lineage["source_url"],
        "providers": {
            "data_gov_in_configured": s.datagovin_configured,
            "ceda_configured": s.ceda_configured,
            "gemini_configured": s.gemini_configured,
            "admin_key_configured": s.admin_configured,
            "open_meteo_enabled": s.open_meteo_enabled,
        },
        "database": describe_database(),
        "rag_documents_count": len(docs),
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/knowledge/documents", tags=["RAG Knowledge"])
def list_knowledge_docs(db: Session = Depends(get_db)):
    return {"documents": list_indexed_documents(db)}


@app.get("/api/knowledge/search", tags=["RAG Knowledge"])
def search_knowledge(
    q: str = Query(..., min_length=2, max_length=240),
    crop: Optional[str] = Query(default=None),
    top_k: int = Query(default=3, ge=1, le=8),
    db: Session = Depends(get_db),
):
    """Retrieve grounded post-harvest storage guidance with exact source citations."""
    return retrieve_storage_guidance(db, query=q, crop_code=crop, top_k=top_k)


@app.get("/api/prices", response_model=List[CommodityPriceOut], tags=["Markets"])
def list_prices(
    crop: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    mandi: Optional[str] = Query(default=None),
    variety: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    provider = ProviderRegistry.get_current_price_provider()
    rows = provider.get_latest_prices(db, crop_code=crop, state=state, mandi_code=mandi)
    if variety:
        vterm = variety.strip().lower()
        rows = [r for r in rows if vterm in str(r.get("variety", "")).lower()]
    if search:
        term = search.strip().lower()
        rows = [
            r for r in rows
            if term in r["mandi_name"].lower()
            or term in r["crop_name"].lower()
            or term in r["state"].lower()
            or term in r["district"].lower()
        ]
    return rows


@app.get("/api/prices/export.csv", tags=["Markets"])
def export_prices_csv(
    crop: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    provider = ProviderRegistry.get_current_price_provider()
    rows = provider.get_latest_prices(db, crop_code=crop, state=state)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Crop", "Variety", "Mandi", "District", "State", "Min Price (INR/qtl)", "Modal Price (INR/qtl)", "Max Price (INR/qtl)", "Arrivals (qtl)", "Market Date", "Source", "Data Mode"])
    for r in rows:
        writer.writerow([
            r["crop_name"], r["variety"], r["mandi_name"], r["district"], r["state"],
            r["min_price"], r["modal_price"], r["max_price"], r["arrivals_quintals"],
            r["market_date"].isoformat(), r["source"], r["data_mode"],
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="harvestiq_mandi_prices.csv"'},
    )


@app.get("/api/prices/history", response_model=HistoricalSeriesOut, tags=["Markets"])
def get_price_history(
    crop: str = Query(..., min_length=1),
    mandi: str = Query(..., min_length=1),
    days: int = Query(default=90, ge=7, le=365),
    db: Session = Depends(get_db),
):
    provider = ProviderRegistry.get_historical_price_provider()
    data = provider.get_historical_series(db, crop_code=crop, mandi_code=mandi, days=days)
    pts = data.get("points") or []
    if not pts:
        raise HTTPException(
            status_code=404,
            detail=f"No {ProviderRegistry.resolve_mode().upper()} historical prices found for crop='{crop}' and mandi='{mandi}'.",
        )
    modals = [p["modal_price"] for p in pts]
    change_pct = ((modals[-1] - modals[0]) / max(modals[0], 1.0)) * 100.0
    stats = {
        "latest": round(modals[-1], 2),
        "period_min": round(min(modals), 2),
        "period_max": round(max(modals), 2),
        "period_avg": round(sum(modals) / len(modals), 2),
        "change_pct": round(change_pct, 2),
    }
    return HistoricalSeriesOut(
        crop_code=data["crop_code"],
        crop_name=data["crop_name"],
        mandi_code=data["mandi_code"],
        mandi_name=data["mandi_name"],
        state=data["state"],
        unit=data["unit"],
        source=data["source"],
        data_mode=data["data_mode"],
        points=[HistoricalPointOut(**p) for p in pts],
        stats=stats,
    )


# --- Forecasting & Logistics & Profit Calculator ---

@app.post("/api/forecast", response_model=ForecastResponse, tags=["Analytics"])
def run_forecast(req: ForecastRequest, db: Session = Depends(get_db)):
    active_mode = ProviderRegistry.resolve_mode()
    lineage = ProviderRegistry.describe_lineage(active_mode)
    provider = ProviderRegistry.get_historical_price_provider(active_mode)
    data = provider.get_historical_series(db, crop_code=req.crop_code, mandi_code=req.mandi_code, days=180)
    pts = data.get("points") or []
    if not pts:
        raise HTTPException(
            status_code=404,
            detail=f"No compatible {active_mode.upper()} historical series available for '{req.crop_code}' at '{req.mandi_code}'.",
        )
    hist_objs = [HistoricalPointOut(**p) for p in pts]
    src_id = data.get("source_id") or lineage["source_id"]
    fc = generate_price_forecast(hist_objs, horizon_days=req.horizon_days, source_id=src_id, data_mode=active_mode)
    return ForecastResponse(
        crop_code=data["crop_code"],
        crop_name=data["crop_name"],
        mandi_code=data["mandi_code"],
        mandi_name=data["mandi_name"],
        current_modal_price=fc["current_modal_price"],
        horizon_days=req.horizon_days,
        expected_price=fc["expected_price"],
        lower_bound=fc["lower_bound"],
        upper_bound=fc["upper_bound"],
        expected_change_pct=fc["expected_change_pct"],
        model_name=fc["model_name"],
        model_version=fc["model_version"],
        baseline_model_name=fc["baseline_model_name"],
        mae=fc["mae"],
        rmse=fc["rmse"],
        mape=fc["mape"],
        wape=fc["wape"],
        baseline_mae=fc["baseline_mae"],
        seasonal_naive_mae=fc["seasonal_naive_mae"],
        training_observations=fc["training_observations"],
        observation_count=fc["observation_count"],
        validation_period=fc["validation_period"],
        history_start_date=fc["history_start_date"],
        history_end_date=fc["history_end_date"],
        last_observation_date=fc["last_observation_date"],
        source_id=src_id,
        source_url=data.get("source_url") or lineage["source_url"],
        quality_checks=fc["quality_checks"],
        beats_baseline=fc["beats_baseline"],
        data_sufficiency=fc["data_sufficiency"],
        confidence_note=fc["confidence_note"],
        limitations=fc["limitations"],
        trend_direction=fc["trend_direction"],
        seasonality_detected=fc["seasonality_detected"],
        source=data["source"],
        data_mode=data["data_mode"],
        historical_tail=hist_objs[-60:],
        forecast_points=fc["forecast_points"],
    )


@app.post("/api/logistics/estimate", tags=["Analytics"])
def estimate_logistics(req: RouteEstimateRequest, db: Session = Depends(get_db)):
    origin = db.query(Mandi).filter(Mandi.code == req.origin_location.lower()).first()
    dest = db.query(Mandi).filter(Mandi.code == req.destination_mandi_code.lower()).first()
    if not dest:
        raise HTTPException(status_code=404, detail="Destination mandi not found.")
    if not origin:
        origin = db.query(Mandi).filter(Mandi.code == "indore").first()
    router = OSMRoutingProvider()
    route = router.estimate_route(
        origin_lat=origin.latitude,
        origin_lon=origin.longitude,
        dest_lat=dest.latitude,
        dest_lon=dest.longitude,
        origin_label=origin.name,
        dest_label=dest.name,
    )
    from app.agents.logistics_agent import _pick_vehicle
    vehicle = _pick_vehicle(req.quantity_quintals)
    dist = float(route["distance_km"])
    freight = round((vehicle["fixed_base"] + dist * vehicle["rate_per_km"] * 1.15) * vehicle["trips"], 2)
    toll = round(max(0.0, dist - 50.0) * 1.65 * vehicle["trips"], 2)
    handling = round(req.quantity_quintals * dest.loading_charge_per_quintal * 0.85, 2)
    return {
        **route,
        "vehicle_type": vehicle["name"],
        "trips": vehicle["trips"],
        "freight_inr": freight,
        "toll_inr": toll,
        "unloading_inr": handling,
        "total_estimated_cost_inr": round(freight + toll + handling, 2),
    }


@app.post("/api/profit/calculate", response_model=ProfitCalculationResponse, tags=["Analytics"])
def calculate_profit(req: ProfitCalculationRequest, db: Session = Depends(get_db)):
    crop = db.query(Crop).filter(Crop.code == req.crop_code.lower()).first()
    risk = "high" if (crop and crop.perishability == "high" and req.storage_days > 10) else ("medium" if req.estimated_loss_percent >= 2.5 else "low")
    return calculate_strategies(req, storage_risk_level=risk)


# --- Multi-Agent Selling Advisor Orchestrator ---

@app.post("/api/analysis", response_model=AnalysisDetailOut, status_code=201, tags=["AI Agents"])
def create_analysis(req: AnalysisRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    check_rate_limit(request, bucket="analysis", limit_per_minute=40)
    verify_origin_if_cookie(request)
    crop = db.query(Crop).filter(Crop.code == req.crop_code.lower()).first()
    if not crop:
        raise HTTPException(status_code=400, detail=f"Unsupported crop '{req.crop_code}'.")
    mandi = db.query(Mandi).filter(Mandi.code == req.local_mandi_code.lower()).first()
    if not mandi:
        raise HTTPException(status_code=400, detail=f"Unknown local mandi '{req.local_mandi_code}'.")

    sid, _err = get_optional_session(request)
    if not sid:
        sid, token, _exp = create_session_token()
        attach_session_cookie(response, token)

    uid = execute_analysis(req.model_dump(), db_factory=SessionLocal, owner_session_id=sid)
    record_audit_log(db, "analysis.create", sid, "selling_analysis", uid, "success", request)
    rec = _get_analysis_or_404(db, uid)
    return _serialize_analysis(rec, caller_session_id=sid)


@app.post("/api/analysis/stream", tags=["AI Agents"])
def create_analysis_stream(req: AnalysisRequest, request: Request, db: Session = Depends(get_db)):
    """Execute the real 6-agent LangGraph orchestrator and stream live SSE events."""
    check_rate_limit(request, bucket="analysis_stream", limit_per_minute=30)
    verify_origin_if_cookie(request)
    crop = db.query(Crop).filter(Crop.code == req.crop_code.lower()).first()
    if not crop:
        raise HTTPException(status_code=400, detail=f"Unsupported crop '{req.crop_code}'.")
    mandi = db.query(Mandi).filter(Mandi.code == req.local_mandi_code.lower()).first()
    if not mandi:
        raise HTTPException(status_code=400, detail=f"Unknown local mandi '{req.local_mandi_code}'.")

    sid, _err = get_optional_session(request)
    new_token = None
    if not sid:
        sid, new_token, _exp = create_session_token()

    payload = req.model_dump()

    def event_generator():
        for evt in stream_analysis_events(payload, db_factory=SessionLocal, owner_session_id=sid):
            yield f"event: {evt['event']}\ndata: {json.dumps(evt, default=str)}\n\n"

    stream_resp = StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )
    if new_token:
        attach_session_cookie(stream_resp, new_token)
    return stream_resp


@app.get("/api/decisions", response_model=List[AnalysisSummaryOut], tags=["AI Agents"])
def list_decisions(limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    return (
        db.query(SellingAnalysis)
        .order_by(SellingAnalysis.created_at.desc())
        .limit(limit)
        .all()
    )


@app.get("/api/analysis/{analysis_uid}", response_model=AnalysisDetailOut, tags=["AI Agents"])
def get_analysis(analysis_uid: str, request: Request, db: Session = Depends(get_db)):
    sid, _ = get_optional_session(request)
    return _serialize_analysis(_get_analysis_or_404(db, analysis_uid), caller_session_id=sid)


@app.get("/api/analysis/{analysis_uid}/agents", tags=["AI Agents"])
def get_analysis_agents(analysis_uid: str, db: Session = Depends(get_db)):
    rec = _get_analysis_or_404(db, analysis_uid)
    return _serialize_analysis(rec)["agent_logs"]


@app.get("/api/analysis/{analysis_uid}/results", tags=["AI Agents"])
def get_analysis_results(analysis_uid: str, db: Session = Depends(get_db)):
    rec = _get_analysis_or_404(db, analysis_uid)
    data = _serialize_analysis(rec)
    return {
        "analysis_uid": data["analysis_uid"],
        "recommended_strategy": data["recommended_strategy"],
        "recommended_net_return_inr": data["recommended_net_return_inr"],
        "evidence_quality": data["evidence_quality"],
        "strategies": data["strategies"],
        "recommendation_payload": data["recommendation_payload"],
    }


@app.post("/api/analysis/{analysis_uid}/confirm", tags=["AI Agents", "Security"])
def confirm_farmer_decision(analysis_uid: str, request: Request, db: Session = Depends(get_db)):
    """Protected human-in-the-loop confirmation (requires valid session owning the analysis)."""
    check_rate_limit(request, bucket="confirm", limit_per_minute=30)
    verify_origin_if_cookie(request)
    sid = require_session(request)
    rec = _get_analysis_or_404(db, analysis_uid)
    if not is_admin_authorized(request) and rec.owner_session_id != sid:
        record_audit_log(db, "analysis.confirm", sid, "selling_analysis", analysis_uid, "denied_forbidden", request)
        raise HTTPException(status_code=403, detail="Forbidden: only the owner session can confirm this analysis.")
    now = datetime.now(timezone.utc)
    rec.farmer_confirmed = True
    rec.confirmed_at = now
    rec.confirmed_by = sid
    db.commit()
    record_audit_log(db, "analysis.confirm", sid, "selling_analysis", analysis_uid, "success", request)
    return {
        "analysis_uid": rec.analysis_uid,
        "farmer_confirmed": True,
        "confirmed_at": now.isoformat(),
        "confirmed_by": sid,
    }


@app.delete("/api/analysis/{analysis_uid}", tags=["AI Agents", "Security"])
def delete_analysis(analysis_uid: str, request: Request, db: Session = Depends(get_db)):
    """Protected delete endpoint (requires analysis owner session or valid X-Admin-Token)."""
    check_rate_limit(request, bucket="delete", limit_per_minute=20)
    verify_origin_if_cookie(request)
    is_admin = is_admin_authorized(request)
    sid = None
    if not is_admin:
        sid = require_session(request)
    rec = _get_analysis_or_404(db, analysis_uid)
    if not is_admin and rec.owner_session_id != sid:
        record_audit_log(db, "analysis.delete", sid or "anonymous", "selling_analysis", analysis_uid, "denied_forbidden", request)
        raise HTTPException(status_code=403, detail="Forbidden: only the owner session or an administrator can delete this analysis.")
    db.delete(rec)
    db.commit()
    record_audit_log(db, "analysis.delete", "admin" if is_admin else (sid or "unknown"), "selling_analysis", analysis_uid, "success", request)
    return {"deleted": True, "analysis_uid": analysis_uid}


@app.get("/api/analysis/{analysis_uid}/report.pdf", tags=["Reports"])
def download_analysis_pdf(analysis_uid: str, db: Session = Depends(get_db)):
    rec = _get_analysis_or_404(db, analysis_uid)
    data = _serialize_analysis(rec)
    pdf_bytes = build_analysis_pdf(data)
    file_name = f"HARVESTIQ_Report_{analysis_uid}.pdf"
    db.add(SavedReport(analysis_id=rec.id, format="pdf", file_name=file_name, file_size_bytes=len(pdf_bytes)))
    db.commit()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{file_name}"'},
    )


# --- User & Protected Admin Settings ---

@app.get("/api/settings", tags=["System"])
def get_app_settings(db: Session = Depends(get_db)):
    row = db.query(ApplicationSetting).filter(ApplicationSetting.key == "preferences").first()
    defaults = {"language": "en", "currency": "INR", "default_unit": "quintal", "data_mode": get_settings().clean_data_mode}
    return {**defaults, **(row.value_json if row else {})}


@app.put("/api/settings", tags=["Security", "System"])
def update_app_settings(req: SettingsUpdateRequest, request: Request, db: Session = Depends(get_db)):
    """Protected global settings update (requires administrator token)."""
    verify_origin_if_cookie(request)
    actor = require_admin(request)
    row = db.query(ApplicationSetting).filter(ApplicationSetting.key == "preferences").first()
    current = {"language": "en", "currency": "INR", "default_unit": "quintal", "data_mode": get_settings().clean_data_mode}
    if row and row.value_json:
        current.update(row.value_json)
    for k, v in req.model_dump(exclude_none=True).items():
        current[k] = v
    if not row:
        row = ApplicationSetting(key="preferences", value_json=current)
        db.add(row)
    else:
        row.value_json = current
    db.commit()
    record_audit_log(db, "settings.update", actor, "application_settings", "preferences", "success", request, {"fields": list(req.model_dump(exclude_none=True).keys())})
    return current


@app.get("/api/admin/settings", tags=["Admin", "Security"])
def get_admin_settings(request: Request, db: Session = Depends(get_db)):
    require_admin(request)
    return get_app_settings(db)


@app.put("/api/admin/settings", tags=["Admin", "Security"])
def update_admin_settings(req: SettingsUpdateRequest, request: Request, db: Session = Depends(get_db)):
    return update_app_settings(req, request, db)


@app.get("/api/admin/audit-logs", tags=["Admin", "Security"])
def list_audit_logs(request: Request, limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    require_admin(request)
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "action": r.action,
            "actor": r.actor,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "outcome": r.outcome,
            "details": r.details_json,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]

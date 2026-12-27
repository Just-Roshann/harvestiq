"""HARVESTIQ Central AI Orchestrator built with LangGraph StateGraph.

Coordinates the 6 specialized agents with:
  - Explicit shared state (OrchestratorState)
  - Parallel branch execution (Mandi -> Forecast alongside Logistics & Storage Risk)
  - Conditional routing for missing/invalid data
  - Consistency & numerical validation checkpoint
  - SQLite persistence of SellingAnalysis, StrategyResult, and AgentExecutionLog
  - Real-time Server-Sent Events (SSE) progress streaming
"""
from __future__ import annotations

import queue
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Generator, Optional

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agents.forecasting_agent import run_forecasting_agent
from app.agents.logistics_agent import run_logistics_agent
from app.agents.mandi_price_agent import run_mandi_price_agent
from app.agents.profitability_agent import run_profitability_agent
from app.agents.state import OrchestratorState
from app.agents.storage_risk_agent import run_storage_risk_agent
from app.agents.strategy_agent import run_selling_strategy_agent
from app.config import get_settings
from app.database import SessionLocal
from app.models import AgentExecutionLog, Crop, SellingAnalysis, StrategyResult
from app.services.financial_engine import to_quintals


EventCallback = Optional[Callable[[Dict[str, Any]], None]]


def _emit(cb: EventCallback, event_type: str, payload: Dict[str, Any]) -> None:
    if cb:
        cb({"event": event_type, "data": payload, "timestamp": datetime.now(timezone.utc).isoformat()})


def _parse_iso(val: Optional[str]) -> Optional[datetime]:
    if not val:
        return None
    try:
        return datetime.fromisoformat(val)
    except ValueError:
        return datetime.now(timezone.utc)


def build_orchestrator_graph(db_factory: Callable[[], Session], on_event: EventCallback = None):
    """Build and compile the LangGraph StateGraph with thread-safe per-node DB sessions."""

    def node_validate(state: OrchestratorState) -> Dict[str, Any]:
        req = state["request"]
        errors = []
        qty_q = 0.0
        try:
            qty_q = float(to_quintals(req["quantity"], req.get("unit", "quintal")))
        except Exception as exc:
            errors.append(str(exc))

        with db_factory() as db:
            crop = db.query(Crop).filter(Crop.code == req["crop_code"].lower()).first()
            if not crop:
                errors.append(f"Unsupported crop '{req['crop_code']}'.")

        valid = len(errors) == 0
        _emit(on_event, "stage", {"stage": "validation", "status": "completed" if valid else "failed", "errors": errors})
        return {"input_valid": valid, "validation_errors": errors, "quantity_quintals": qty_q}

    def route_after_validate(state: OrchestratorState):
        if not state.get("input_valid", False):
            return ["invalid_end"]
        return ["agent_01_mandi_price", "agent_03_logistics", "agent_04_storage_risk"]

    def node_invalid_end(state: OrchestratorState) -> Dict[str, Any]:
        return {"warnings": state.get("validation_errors", ["Validation failed."]), "consistency_ok": False}

    def node_agent_01(state: OrchestratorState) -> Dict[str, Any]:
        _emit(on_event, "agent_started", {"agent_id": "agent_01_mandi_price", "agent_name": "Mandi Price Intelligence Agent", "step_order": 1})
        with db_factory() as db:
            res = run_mandi_price_agent(state, db)
        _emit(on_event, "agent_completed", res["agent_logs"][0])
        return res

    def node_agent_02(state: OrchestratorState) -> Dict[str, Any]:
        _emit(on_event, "agent_started", {"agent_id": "agent_02_forecasting", "agent_name": "Price Forecasting Agent", "step_order": 2})
        with db_factory() as db:
            res = run_forecasting_agent(state, db)
        _emit(on_event, "agent_completed", res["agent_logs"][0])
        return res

    def node_agent_03(state: OrchestratorState) -> Dict[str, Any]:
        _emit(on_event, "agent_started", {"agent_id": "agent_03_logistics", "agent_name": "Logistics Cost Agent", "step_order": 3})
        with db_factory() as db:
            res = run_logistics_agent(state, db)
        _emit(on_event, "agent_completed", res["agent_logs"][0])
        return res

    def node_agent_04(state: OrchestratorState) -> Dict[str, Any]:
        _emit(on_event, "agent_started", {"agent_id": "agent_04_storage_risk", "agent_name": "Storage Risk Agent", "step_order": 4})
        with db_factory() as db:
            res = run_storage_risk_agent(state, db)
        _emit(on_event, "agent_completed", res["agent_logs"][0])
        return res

    def node_agent_05(state: OrchestratorState) -> Dict[str, Any]:
        _emit(on_event, "agent_started", {"agent_id": "agent_05_profitability", "agent_name": "Profitability Analysis Agent", "step_order": 5})
        res = run_profitability_agent(state)
        _emit(on_event, "agent_completed", res["agent_logs"][0])
        return res

    def node_agent_06(state: OrchestratorState) -> Dict[str, Any]:
        _emit(on_event, "agent_started", {"agent_id": "agent_06_selling_strategy", "agent_name": "Selling Strategy Agent", "step_order": 6})
        res = run_selling_strategy_agent(state)
        _emit(on_event, "agent_completed", res["agent_logs"][0])
        return res

    def node_consistency(state: OrchestratorState) -> Dict[str, Any]:
        ok = bool(state.get("consistency_ok", False)) and bool(state.get("strategy_output"))
        _emit(on_event, "stage", {"stage": "consistency_check", "status": "completed" if ok else "warning"})
        return {"consistency_ok": ok}

    graph = StateGraph(OrchestratorState)
    graph.add_node("validate_input", node_validate)
    graph.add_node("invalid_end", node_invalid_end)
    graph.add_node("agent_01_mandi_price", node_agent_01)
    graph.add_node("agent_02_forecasting", node_agent_02)
    graph.add_node("agent_03_logistics", node_agent_03)
    graph.add_node("agent_04_storage_risk", node_agent_04)
    graph.add_node("agent_05_profitability", node_agent_05)
    graph.add_node("agent_06_selling_strategy", node_agent_06)
    graph.add_node("consistency_check", node_consistency)

    graph.add_edge(START, "validate_input")
    graph.add_conditional_edges(
        "validate_input",
        route_after_validate,
        ["invalid_end", "agent_01_mandi_price", "agent_03_logistics", "agent_04_storage_risk"],
    )
    graph.add_edge("invalid_end", END)
    graph.add_edge("agent_01_mandi_price", "agent_02_forecasting")
    # Join all 3 parallel investigation branches into Profitability Analysis Agent
    graph.add_edge(["agent_02_forecasting", "agent_03_logistics", "agent_04_storage_risk"], "agent_05_profitability")
    graph.add_edge("agent_05_profitability", "agent_06_selling_strategy")
    graph.add_edge("agent_06_selling_strategy", "consistency_check")
    graph.add_edge("consistency_check", END)

    return graph.compile()


def _persist_analysis(
    db: Session,
    analysis_uid: str,
    req: Dict[str, Any],
    final_state: Dict[str, Any],
    owner_session_id: Optional[str] = None,
) -> SellingAnalysis:
    settings = get_settings()
    mandi = final_state.get("mandi_intelligence") or {}
    profit = final_state.get("profitability_output") or {}
    strat_rec = final_state.get("strategy_output") or {}
    now = datetime.now(timezone.utc)

    crop = db.query(Crop).filter(Crop.code == req["crop_code"].lower()).first()
    dedup_warnings = list(dict.fromkeys(final_state.get("warnings") or []))

    from app.services.validation import validate_recommendation_readiness
    ready, readiness_status, readiness_notes = validate_recommendation_readiness(
        mandi=mandi,
        forecast=final_state.get("forecast_output") or {},
        profit=profit,
        consistency_ok=bool(final_state.get("consistency_ok", False)),
    )
    dedup_warnings.extend([n for n in readiness_notes if n not in dedup_warnings])

    record = SellingAnalysis(
        analysis_uid=analysis_uid,
        crop_code=req["crop_code"].lower(),
        crop_name=crop.name if crop else req["crop_code"].title(),
        quantity_quintals=float(final_state.get("quantity_quintals") or req["quantity"]),
        origin_location=req["origin_location"],
        local_mandi_code=req["local_mandi_code"].lower(),
        destination_mandi_code=(final_state.get("logistics_output") or {}).get("destination_mandi_code")
        or req.get("destination_mandi_code"),
        storage_days=int(req.get("storage_days", 30)),
        storage_type=req.get("storage_type", "warehouse"),
        data_mode=mandi.get("data_mode") or settings.clean_data_mode,
        ai_provider=final_state.get("ai_provider_used") or "deterministic_demo",
        status="completed" if (final_state.get("input_valid") and strat_rec and ready) else "failed",
        recommended_strategy=strat_rec.get("recommended_strategy"),
        recommended_net_return_inr=strat_rec.get("recommended_net_return_inr"),
        evidence_quality=strat_rec.get("evidence_quality"),
        farmer_confirmed=False,
        owner_session_id=owner_session_id,
        request_payload=req,
        recommendation_payload={
            **strat_rec,
            "readiness_status": readiness_status,
            "disclaimer": (
                "HARVESTIQ provides estimated agricultural market intelligence and decision support. "
                "Prices, forecasts, logistics expenses, and storage risks may change. Recommendations "
                "are not guaranteed financial outcomes. The farmer retains the final selling decision."
            ),
            "mandi_summary": {
                "local_market": mandi.get("local_market"),
                "destination_market": mandi.get("destination_market"),
                "price_spread_inr_per_qtl": mandi.get("price_spread_inr_per_qtl"),
                "source": mandi.get("source"),
                "source_id": mandi.get("source_id"),
                "source_url": mandi.get("source_url"),
                "freshness": mandi.get("freshness"),
                "report_label": mandi.get("report_label"),
                "market_date": mandi.get("market_date"),
                "validation_summary": mandi.get("validation_summary"),
            },
            "forecast_summary": {
                k: v
                for k, v in (final_state.get("forecast_output") or {}).items()
                if k != "forecast_points"
            },
            "forecast_points": (final_state.get("forecast_output") or {}).get("forecast_points", []),
            "logistics_summary": final_state.get("logistics_output"),
            "storage_summary": final_state.get("storage_risk_output"),
            "rag_citations": (final_state.get("storage_risk_output") or {}).get("rag_citations", []),
            "consistency_ok": final_state.get("consistency_ok", False),
        },
        warnings_json=dedup_warnings,
        created_at=now,
        completed_at=now,
    )
    db.add(record)
    db.flush()

    for s in profit.get("strategies") or []:
        db.add(
            StrategyResult(
                analysis_id=record.id,
                strategy_key=s["strategy_key"],
                label=s["label"],
                rank=s["rank"],
                market_name=s["market_name"],
                effective_quantity_quintals=s["effective_quantity_quintals"],
                expected_price_per_quintal=s["selling_price_per_quintal"],
                gross_revenue_inr=s["gross_revenue_inr"],
                total_expenses_inr=s["expenses"]["total_expenses_inr"],
                net_return_inr=s["net_return_inr"],
                downside_net_return_inr=s["downside_net_return_inr"],
                upside_net_return_inr=s["upside_net_return_inr"],
                risk_level=s["risk_level"],
                breakdown_json={
                    **s["expenses"],
                    "calculation_audit": s.get("calculation_audit", []),
                    "net_return_per_quintal_inr": s.get("net_return_per_quintal_inr"),
                    "difference_vs_sell_now_inr": s.get("difference_vs_sell_now_inr"),
                    "roi_vs_immediate_pct": s.get("roi_vs_immediate_pct"),
                    "loss_percent": s.get("loss_percent"),
                },
                assumptions_json=s.get("assumptions", []),
            )
        )

    for log in sorted(final_state.get("agent_logs") or [], key=lambda l: l["step_order"]):
        db.add(
            AgentExecutionLog(
                analysis_id=record.id,
                agent_id=log["agent_id"],
                agent_name=log["agent_name"],
                step_order=log["step_order"],
                status=log["status"],
                task_description=log.get("task_description", ""),
                summary=log.get("summary", ""),
                started_at=_parse_iso(log.get("started_at")),
                completed_at=_parse_iso(log.get("completed_at")),
                duration_ms=log.get("duration_ms"),
                tools_used_json=log.get("tools_used_json", []),
                output_json=log.get("output_json", {}),
                warnings_json=log.get("warnings_json", []),
                error_message=log.get("error_message"),
            )
        )

    db.commit()
    db.refresh(record)
    return record


def execute_analysis(
    req: Dict[str, Any],
    db_factory: Callable[[], Session] = SessionLocal,
    on_event: EventCallback = None,
    owner_session_id: Optional[str] = None,
) -> str:
    """Execute the full 6-agent LangGraph pipeline and persist results; returns analysis_uid."""
    analysis_uid = f"HIQ-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    _emit(on_event, "started", {"analysis_uid": analysis_uid})

    app_graph = build_orchestrator_graph(db_factory=db_factory, on_event=on_event)
    initial_state: OrchestratorState = {
        "analysis_uid": analysis_uid,
        "request": req,
        "data_mode": get_settings().clean_data_mode,
        "agent_logs": [],
        "warnings": [],
    }
    final_state = app_graph.invoke(initial_state)

    with db_factory() as db:
        _persist_analysis(db, analysis_uid, req, final_state, owner_session_id=owner_session_id)

    _emit(on_event, "completed", {"analysis_uid": analysis_uid, "status": "completed" if final_state.get("input_valid") else "failed"})
    return analysis_uid


def stream_analysis_events(
    req: Dict[str, Any],
    db_factory: Callable[[], Session] = SessionLocal,
    owner_session_id: Optional[str] = None,
) -> Generator[Dict[str, Any], None, None]:
    """Run the real LangGraph pipeline on a worker thread and yield live execution events."""
    q: queue.Queue = queue.Queue()
    sentinel = object()

    def worker():
        try:
            execute_analysis(req, db_factory=db_factory, on_event=q.put, owner_session_id=owner_session_id)
        except Exception as exc:
            q.put({"event": "error", "data": {"message": str(exc)}, "timestamp": datetime.now(timezone.utc).isoformat()})
        finally:
            q.put(sentinel)

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    while True:
        item = q.get()
        if item is sentinel:
            break
        yield item

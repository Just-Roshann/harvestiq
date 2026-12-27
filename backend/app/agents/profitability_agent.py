"""Agent 05: Profitability Analysis Agent (delegates ALL arithmetic to deterministic Decimal engine)."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Dict

from app.schemas import ProfitCalculationRequest
from app.services.financial_engine import calculate_strategies, verify_consistency


def run_profitability_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    started = datetime.now(timezone.utc)
    t0 = time.perf_counter()
    req = state["request"]
    mandi = state.get("mandi_intelligence") or {}
    forecast = state.get("forecast_output") or {}
    logistics = state.get("logistics_output") or {}
    storage = state.get("storage_risk_output") or {}

    local_mkt = mandi.get("local_market") or {}
    dest_mkt = mandi.get("destination_market") or {}

    calc_req = ProfitCalculationRequest(
        crop_code=req["crop_code"].lower(),
        quantity=float(state.get("quantity_quintals") or req["quantity"]),
        unit="quintal",
        current_local_price=float(local_mkt.get("modal_price", 2400.0)),
        future_expected_price=float(forecast.get("expected_price", local_mkt.get("modal_price", 2400.0))),
        future_low_price=float(forecast.get("lower_bound", local_mkt.get("modal_price", 2400.0) * 0.92)),
        future_high_price=float(forecast.get("upper_bound", local_mkt.get("modal_price", 2400.0) * 1.08)),
        destination_price=float(dest_mkt.get("modal_price", local_mkt.get("modal_price", 2400.0))),
        storage_days=int(storage.get("storage_days", req.get("storage_days", 30))),
        storage_cost_per_q_per_month=float(storage.get("cost_per_quintal_per_month_inr", 28.0)),
        estimated_loss_percent=float(storage.get("estimated_loss_percent", 1.0)),
        local_transport_cost=float(logistics.get("local_transport_cost_inr", 1500.0)),
        alt_transport_cost=float(logistics.get("alt_freight_cost_inr", 12000.0)),
        handling_cost_per_quintal=float(logistics.get("loading_per_quintal_inr", 18.0)),
        market_fee_percent=float(local_mkt.get("market_fee_percent", 1.5)),
        commission_percent=float(local_mkt.get("commission_percent", 2.0)),
        loading_unloading_alt_extra=float(logistics.get("loading_unloading_extra_inr", 1800.0)),
    )

    result = calculate_strategies(
        calc_req,
        local_market_name=local_mkt.get("mandi_name", "Local Mandi"),
        dest_market_name=dest_mkt.get("mandi_name", "Alternative Mandi"),
        dest_market_fee_pct=float(dest_mkt.get("market_fee_percent", 1.5)),
        dest_commission_pct=float(dest_mkt.get("commission_percent", 2.0)),
        storage_risk_level=storage.get("risk_level", "medium"),
        transit_loss_pct=float(logistics.get("transit_loss_percent", 0.25)),
    )

    consistent, audit_issues = verify_consistency(result)
    out_dict = result.model_dump()
    out_dict["audit_passed"] = consistent
    out_dict["audit_issues"] = audit_issues

    top = result.strategies[0]
    summary = (
        f"Deterministic Decimal calculation ranked #{1} {top.label} at INR {top.net_return_inr:,.2f} "
        f"({top.difference_vs_sell_now_inr:+,.2f} vs immediate sale). Audit: {'PASSED' if consistent else 'REVIEW'}."
    )
    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))

    return {
        "profitability_output": out_dict,
        "consistency_ok": consistent,
        "warnings": audit_issues,
        "agent_logs": [
            {
                "agent_id": "agent_05_profitability",
                "agent_name": "Profitability Analysis Agent",
                "step_order": 5,
                "status": "completed" if consistent else "warning",
                "task_description": "Compute deterministic INR gross revenue, expenses, spoilage impact, and downside/base/upside scenarios.",
                "summary": summary,
                "started_at": started.isoformat(),
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "duration_ms": duration_ms,
                "tools_used_json": ["DecimalFinancialEngine", "ScenarioStressTester", "ArithmeticAuditor"],
                "output_json": {
                    "best_strategy_key": result.best_strategy_key,
                    "best_net_return_inr": result.best_net_return_inr,
                    "gain_over_sell_now_inr": result.gain_over_sell_now_inr,
                    "audit_passed": consistent,
                },
                "warnings_json": audit_issues,
            }
        ],
    }

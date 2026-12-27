"""Agent 02: Price Forecasting Agent."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.providers.demo_provider import DemoMandiPriceProvider
from app.schemas import HistoricalPointOut
from app.services.forecasting import generate_price_forecast


def run_forecasting_agent(state: Dict[str, Any], db: Session) -> Dict[str, Any]:
    started = datetime.now(timezone.utc)
    t0 = time.perf_counter()
    req = state["request"]
    mandi_intel = state.get("mandi_intelligence") or {}
    local_mkt = mandi_intel.get("local_market") or {}
    crop_code = req["crop_code"].lower()
    local_code = local_mkt.get("mandi_code") or req["local_mandi_code"].lower()
    horizon_days = int(req.get("storage_days", 30))

    provider = DemoMandiPriceProvider()
    series = provider.get_historical_series(db, crop_code=crop_code, mandi_code=local_code, days=180)
    raw_points = series.get("points") or []

    tools_used = ["HistoricalPriceDB", "RidgeHarmonicTrendModel", "WalkForwardBacktest"]
    warnings = []

    if not raw_points:
        spot = float(local_mkt.get("modal_price") or 2400.0)
        warnings.append("Historical series unavailable; forecast defaulted conservatively to current spot price with ±10% band.")
        output = {
            "current_modal_price": spot,
            "horizon_days": horizon_days,
            "expected_price": spot,
            "lower_bound": round(spot * 0.90, 2),
            "upper_bound": round(spot * 1.10, 2),
            "expected_change_pct": 0.0,
            "model_name": "Flat Spot Fallback",
            "data_sufficiency": "missing",
            "trend_direction": "sideways",
            "beats_baseline": False,
            "limitations": warnings,
        }
        status = "warning"
        summary = f"No history found for {local_code}; held flat at INR {spot:,.0f}/qtl."
    else:
        hist_objs = [HistoricalPointOut(**p) for p in raw_points]
        fc = generate_price_forecast(hist_objs, horizon_days=horizon_days)
        fc["horizon_days"] = horizon_days
        fc["historical_observations"] = len(hist_objs)
        fc["source"] = series.get("source", "")
        # Trim raw forecast points inside agent log summary to keep payload lean
        output = {k: v for k, v in fc.items() if k != "forecast_points"}
        output["forecast_points_preview"] = [p.model_dump() for p in fc["forecast_points"][::max(1, len(fc["forecast_points"]) // 10)]]
        output["forecast_points"] = [p.model_dump() for p in fc["forecast_points"]]
        if not fc["beats_baseline"]:
            warnings.append("Forecast model MAE did not beat naive baseline; conservatively blended forecast used.")
        status = "completed"
        summary = (
            f"{horizon_days}-day forecast for {local_mkt.get('mandi_name', local_code)}: "
            f"INR {fc['expected_price']:,.0f}/qtl ({fc['expected_change_pct']:+.1f}% vs spot), "
            f"range INR {fc['lower_bound']:,.0f}–{fc['upper_bound']:,.0f}. "
            f"Model MAPE: {fc['mape']}% ({fc['data_sufficiency']} history)."
        )

    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))
    return {
        "forecast_output": output,
        "warnings": warnings,
        "agent_logs": [
            {
                "agent_id": "agent_02_forecasting",
                "agent_name": "Price Forecasting Agent",
                "step_order": 2,
                "status": status,
                "task_description": f"Analyze historical trends and project {horizon_days}-day price range with baseline validation.",
                "summary": summary,
                "started_at": started.isoformat(),
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "duration_ms": duration_ms,
                "tools_used_json": tools_used,
                "output_json": {k: v for k, v in output.items() if k != "forecast_points"},
                "warnings_json": warnings,
            }
        ],
    }

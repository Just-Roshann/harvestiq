"""Agent 02: Price Forecasting Agent (strict ProviderRegistry lineage — NEVER mixes LIVE and DEMO)."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.providers.registry import ProviderRegistry
from app.schemas import HistoricalPointOut
from app.services.forecasting import MODEL_VERSION, generate_price_forecast


def run_forecasting_agent(state: Dict[str, Any], db: Session) -> Dict[str, Any]:
    started = datetime.now(timezone.utc)
    t0 = time.perf_counter()
    req = state["request"]
    mandi_intel = state.get("mandi_intelligence") or {}
    local_mkt = mandi_intel.get("local_market") or {}
    crop_code = req["crop_code"].lower()
    local_code = local_mkt.get("mandi_code") or req["local_mandi_code"].lower()
    horizon_days = int(req.get("storage_days", 30))

    # Strict lineage: use the EXACT same data_mode as Mandi Price Intelligence Agent
    active_mode = ProviderRegistry.resolve_mode(mandi_intel.get("data_mode") or state.get("data_mode"))
    lineage = ProviderRegistry.describe_lineage(active_mode)
    hist_provider = ProviderRegistry.get_historical_price_provider(active_mode)
    series = hist_provider.get_historical_series(db, crop_code=crop_code, mandi_code=local_code, days=180)
    raw_points = series.get("points") or []
    src_id = series.get("source_id") or lineage["source_id"]
    src_name = series.get("source") or lineage["source_name"]

    tools_used = ["ProviderRegistry", src_id, "RidgeHarmonicTrendModel", "ChronologicalHoldoutBacktest"]
    warnings = []

    if not raw_points:
        spot = float(local_mkt.get("modal_price") or 2400.0)
        warnings.append(
            f"No compatible {active_mode.upper()} historical series found for {local_code} (strict lineage enforced: DEMO history refused in LIVE mode)."
        )
        output = {
            "current_modal_price": spot,
            "horizon_days": horizon_days,
            "expected_price": spot,
            "lower_bound": round(spot * 0.90, 2),
            "upper_bound": round(spot * 1.10, 2),
            "expected_change_pct": 0.0,
            "model_name": "Insufficient History (Spot Hold)",
            "model_version": MODEL_VERSION,
            "source_id": src_id,
            "source": src_name,
            "data_mode": active_mode,
            "observation_count": 0,
            "data_sufficiency": "missing",
            "trend_direction": "sideways",
            "beats_baseline": False,
            "limitations": warnings,
        }
        status = "warning"
        summary = f"No {active_mode.upper()} historical series found for {local_code}; held flat at INR {spot:,.0f}/qtl."
    else:
        hist_objs = [HistoricalPointOut(**p) for p in raw_points]
        fc = generate_price_forecast(
            hist_objs,
            horizon_days=horizon_days,
            source_id=src_id,
            data_mode=active_mode,
        )
        fc["horizon_days"] = horizon_days
        fc["historical_observations"] = fc["observation_count"]
        fc["source"] = src_name
        fc["source_url"] = series.get("source_url") or lineage["source_url"]
        output = {k: v for k, v in fc.items() if k != "forecast_points"}
        output["forecast_points_preview"] = [
            p.model_dump() for p in fc["forecast_points"][:: max(1, len(fc["forecast_points"]) // 10)]
        ]
        output["forecast_points"] = [p.model_dump() for p in fc["forecast_points"]]
        if not fc["beats_baseline"]:
            warnings.append("Forecast model MAE did not beat best naive/seasonal-naive baseline; conservatively blended.")
        if fc["data_sufficiency"] in ("limited", "insufficient"):
            warnings.append(f"Limited historical observations ({fc['observation_count']}); wide prediction intervals apply.")
        status = "completed"
        summary = (
            f"{horizon_days}d forecast ({active_mode.upper()}, n={fc['observation_count']}): "
            f"INR {fc['expected_price']:,.0f}/qtl ({fc['expected_change_pct']:+.1f}% vs spot), "
            f"range INR {fc['lower_bound']:,.0f}–{fc['upper_bound']:,.0f}. "
            f"WAPE: {fc['wape']}% (MAE INR {fc['mae']})."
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
                "task_description": f"Analyze same-lineage historical series and project {horizon_days}-day band with baseline validation.",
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

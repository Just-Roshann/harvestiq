"""Agent 01: Mandi Price Intelligence Agent."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Crop, Mandi
from app.providers.registry import ProviderRegistry
from app.services.validation import validate_market_records


def run_mandi_price_agent(state: Dict[str, Any], db: Session) -> Dict[str, Any]:
    started = datetime.now(timezone.utc)
    t0 = time.perf_counter()
    req = state["request"]
    crop_code = req["crop_code"].lower()
    local_code = req["local_mandi_code"].lower()
    dest_code = (req.get("destination_mandi_code") or "").lower() or None

    active_mode = ProviderRegistry.resolve_mode(state.get("data_mode"))
    lineage = ProviderRegistry.describe_lineage(active_mode)
    provider = ProviderRegistry.get_current_price_provider(active_mode)
    tools_used = ["ProviderRegistry", "MarketRecordValidator", lineage["source_id"]]
    warnings = []

    if active_mode == "demo":
        warnings.append(
            "Market prices use HARVESTIQ Simulated Reference Dataset (DEMO). Configure DATA_GOV_IN_API_KEY or CEDA_API_KEY and set DATA_MODE=live for official daily mandi reports."
        )

    crop = db.query(Crop).filter(Crop.code == crop_code).first()
    if not crop:
        raise ValueError(f"Unknown crop code: {crop_code}")

    raw_prices = provider.get_latest_prices(db, crop_code=crop_code)
    prices, val_issues, val_summary = validate_market_records(raw_prices)
    warnings.extend(val_issues)
    if not prices:
        return {
            "mandi_intelligence": {
                "status": "missing",
                "error": "No validated market price records found for active DATA_MODE.",
                "data_mode": active_mode,
                "source": lineage["source_name"],
                "source_id": lineage["source_id"],
                "source_url": lineage["source_url"],
                "validation_summary": val_summary,
            },
            "warnings": [
                f"No validated {active_mode.upper()} market price records available for {crop.name} "
                f"(refused to silently mix { 'DEMO' if active_mode == 'live' else 'LIVE' } data)."
            ],
            "agent_logs": [
                {
                    "agent_id": "agent_01_mandi_price",
                    "agent_name": "Mandi Price Intelligence Agent",
                    "step_order": 1,
                    "status": "warning",
                    "task_description": "Retrieve latest mandi prices via central ProviderRegistry and validate integrity.",
                    "summary": f"No validated {active_mode.upper()} price records found for {crop.name}.",
                    "started_at": started.isoformat(),
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "duration_ms": int((time.perf_counter() - t0) * 1000),
                    "tools_used_json": tools_used,
                    "output_json": {"error": "No price records", "data_mode": active_mode, "validation_summary": val_summary},
                    "warnings_json": warnings,
                }
            ],
        }

    # Find local mandi price
    local_rec = next((p for p in prices if p["mandi_code"] == local_code), None)
    if not local_rec:
        local_rec = prices[0]
        warnings.append(f"Selected local mandi '{local_code}' lacked a record; substituted {local_rec['mandi_name']}.")

    # Determine alternative mandi: user-chosen or highest-spread candidate within top alternatives
    alt_candidates = [p for p in prices if p["mandi_code"] != local_rec["mandi_code"]]
    if dest_code:
        dest_rec = next((p for p in alt_candidates if p["mandi_code"] == dest_code), None)
        if not dest_rec:
            dest_rec = alt_candidates[0] if alt_candidates else local_rec
            warnings.append(f"Requested destination '{dest_code}' unavailable; used {dest_rec['mandi_name']}.")
    else:
        dest_rec = alt_candidates[0] if alt_candidates else local_rec

    spread = round(float(dest_rec["modal_price"]) - float(local_rec["modal_price"]), 2)
    spread_pct = round((spread / max(float(local_rec["modal_price"]), 1.0)) * 100.0, 2)

    local_mandi = db.query(Mandi).filter(Mandi.code == local_rec["mandi_code"]).first()
    dest_mandi = db.query(Mandi).filter(Mandi.code == dest_rec["mandi_code"]).first()

    # Check data freshness
    today = datetime.now(timezone.utc).date()
    age_days = (today - local_rec["market_date"]).days
    freshness = "fresh" if age_days <= 2 else ("aging" if age_days <= 7 else "stale")
    if freshness != "fresh":
        warnings.append(f"Latest market quote is {age_days} days old.")

    output = {
        "crop_code": crop.code,
        "crop_name": crop.name,
        "crop_name_hi": crop.name_hi,
        "msp_inr_per_quintal": crop.msp_inr_per_quintal,
        "data_mode": local_rec["data_mode"],
        "source": local_rec["source"],
        "source_id": lineage["source_id"],
        "source_url": local_rec.get("source_url") or lineage["source_url"],
        "freshness": freshness,
        "report_label": "LATEST AVAILABLE MARKET REPORT" if active_mode == "live" else "SIMULATED DEMO REFERENCE",
        "market_date": local_rec["market_date"].isoformat(),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "validation_summary": val_summary,
        "markets_analysed_count": len(prices),
        "local_market": {
            "mandi_code": local_rec["mandi_code"],
            "mandi_name": local_rec["mandi_name"],
            "district": local_rec["district"],
            "state": local_rec["state"],
            "min_price": local_rec["min_price"],
            "max_price": local_rec["max_price"],
            "modal_price": local_rec["modal_price"],
            "market_date": local_rec["market_date"].isoformat(),
            "arrivals_quintals": local_rec["arrivals_quintals"],
            "market_fee_percent": local_mandi.market_fee_percent if local_mandi else 1.5,
            "commission_percent": local_mandi.commission_percent if local_mandi else 2.0,
            "loading_charge_per_quintal": local_mandi.loading_charge_per_quintal if local_mandi else 18.0,
            "latitude": local_mandi.latitude if local_mandi else 22.7196,
            "longitude": local_mandi.longitude if local_mandi else 75.8577,
        },
        "destination_market": {
            "mandi_code": dest_rec["mandi_code"],
            "mandi_name": dest_rec["mandi_name"],
            "district": dest_rec["district"],
            "state": dest_rec["state"],
            "min_price": dest_rec["min_price"],
            "max_price": dest_rec["max_price"],
            "modal_price": dest_rec["modal_price"],
            "market_date": dest_rec["market_date"].isoformat(),
            "arrivals_quintals": dest_rec["arrivals_quintals"],
            "market_fee_percent": dest_mandi.market_fee_percent if dest_mandi else 1.5,
            "commission_percent": dest_mandi.commission_percent if dest_mandi else 2.0,
            "loading_charge_per_quintal": dest_mandi.loading_charge_per_quintal if dest_mandi else 20.0,
            "latitude": dest_mandi.latitude if dest_mandi else 28.7077,
            "longitude": dest_mandi.longitude if dest_mandi else 77.1786,
        },
        "price_spread_inr_per_qtl": spread,
        "price_spread_pct": spread_pct,
        "top_markets": [
            {
                "mandi_code": p["mandi_code"],
                "mandi_name": p["mandi_name"],
                "state": p["state"],
                "modal_price": p["modal_price"],
                "min_price": p["min_price"],
                "max_price": p["max_price"],
            }
            for p in prices[:6]
        ],
    }

    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))
    summary = (
        f"Compared {len(prices)} mandis for {crop.name}. "
        f"Local {local_rec['mandi_name']}: INR {local_rec['modal_price']:,.0f}/qtl vs "
        f"{dest_rec['mandi_name']}: INR {dest_rec['modal_price']:,.0f}/qtl "
        f"({spread:+,.0f}/qtl, {spread_pct:+.1f}% spread)."
    )

    return {
        "mandi_intelligence": output,
        "warnings": warnings,
        "agent_logs": [
            {
                "agent_id": "agent_01_mandi_price",
                "agent_name": "Mandi Price Intelligence Agent",
                "step_order": 1,
                "status": "completed",
                "task_description": "Retrieve latest mandi prices, compare spreads, verify freshness, and select alternative market.",
                "summary": summary,
                "started_at": started.isoformat(),
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "duration_ms": duration_ms,
                "tools_used_json": tools_used,
                "output_json": {
                    "markets_compared": len(prices),
                    "local_modal_inr": local_rec["modal_price"],
                    "dest_modal_inr": dest_rec["modal_price"],
                    "spread_inr_per_qtl": spread,
                    "freshness": freshness,
                    "source": local_rec["source"],
                },
                "warnings_json": warnings,
            }
        ],
    }

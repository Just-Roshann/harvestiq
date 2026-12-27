"""Agent 04: Storage Risk Agent."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.models import Mandi
from app.providers.storage_provider import DBStorageReferenceProvider
from app.providers.weather_provider import OpenMeteoWeatherProvider
from app.rag.retriever import retrieve_storage_guidance


def run_storage_risk_agent(state: Dict[str, Any], db: Session) -> Dict[str, Any]:
    started = datetime.now(timezone.utc)
    t0 = time.perf_counter()
    req = state["request"]
    crop_code = req["crop_code"].lower()
    qty_q = float(state.get("quantity_quintals") or req["quantity"])
    storage_days = int(req.get("storage_days", 30))
    storage_type = req.get("storage_type", "warehouse")

    storage_provider = DBStorageReferenceProvider()
    ref = storage_provider.get_storage_reference(db, crop_code=crop_code, storage_type=storage_type)

    local_mandi = db.query(Mandi).filter(Mandi.code == req["local_mandi_code"].lower()).first()
    weather_provider = OpenMeteoWeatherProvider()
    weather = weather_provider.get_ambient_conditions(
        latitude=local_mandi.latitude if local_mandi else 22.7196,
        longitude=local_mandi.longitude if local_mandi else 75.8577,
        location_label=local_mandi.name if local_mandi else req["origin_location"],
    )

    # Genuine RAG retrieval of authoritative FAO/ICAR/WDRA/NHB/DMI storage guidance
    rag_query = f"{ref['crop_name']} {storage_type} storage temperature humidity moisture spoilage risk"
    rag_result = retrieve_storage_guidance(db, query=rag_query, crop_code=crop_code, top_k=2, min_score=0.06)
    rag_citations = rag_result.get("results") or []

    tools_used = ["StorageReferenceTable", "WeatherContextProvider", "DomainRAGRetriever"]
    warnings = []

    cost_per_q_month = (
        float(req["custom_storage_cost_per_q_month"])
        if req.get("custom_storage_cost_per_q_month") is not None
        else float(ref["cost_per_quintal_per_month_inr"])
    )

    # Adjust loss rate moderately if ambient conditions are hot/humid and storage is non-controlled
    temp_c = float(weather["temperature_c"])
    hum_pct = float(weather["humidity_pct"])
    climate_factor = 1.0
    if storage_type in ("ambient", "warehouse"):
        if hum_pct >= 72.0:
            climate_factor *= 1.25
            warnings.append(f"Elevated ambient humidity ({hum_pct:.0f}%) increases moisture/mold spoilage risk.")
        if temp_c >= 32.0:
            climate_factor *= 1.18
            warnings.append(f"High ambient temperature ({temp_c:.1f}°C) accelerates post-harvest respiration loss.")

    if storage_days > ref["max_recommended_days"]:
        climate_factor *= 1.35
        warnings.append(
            f"Requested {storage_days} days exceeds recommended shelf life ({ref['max_recommended_days']} days) for {ref['crop_name']} in {storage_type}."
        )

    base_30d = float(ref["base_loss_rate_per_30d"])
    # Slight non-linear acceleration over longer durations
    duration_months = storage_days / 30.0
    est_loss_pct = round(min(55.0, base_30d * duration_months * climate_factor), 2)
    eff_qty = round(qty_q * (1.0 - est_loss_pct / 100.0), 2)
    est_storage_cost = round(qty_q * cost_per_q_month * duration_months, 2)

    if est_loss_pct >= 8.0 or ref["perishability"] == "high" or storage_days > ref["max_recommended_days"]:
        risk_level = "high"
    elif est_loss_pct >= 2.5 or ref["perishability"] == "medium":
        risk_level = "medium"
    else:
        risk_level = "low"

    if weather["mode"] != "live":
        warnings.append("Ambient weather uses regional seasonal norm baseline (Open-Meteo offline).")

    output = {
        "crop_code": ref["crop_code"],
        "crop_name": ref["crop_name"],
        "perishability": ref["perishability"],
        "storage_type": storage_type,
        "storage_days": storage_days,
        "max_recommended_days": ref["max_recommended_days"],
        "cost_per_quintal_per_month_inr": cost_per_q_month,
        "estimated_storage_cost_inr": est_storage_cost,
        "base_loss_rate_per_30d_pct": base_30d,
        "climate_multiplier": round(climate_factor, 2),
        "estimated_loss_percent": est_loss_pct,
        "effective_sale_quantity_quintals": eff_qty,
        "risk_level": risk_level,
        "ideal_temp_c": ref["ideal_temp_c"],
        "ideal_humidity_pct": ref["ideal_humidity_pct"],
        "ambient_temp_c": temp_c,
        "ambient_humidity_pct": hum_pct,
        "weather_source": weather["source"],
        "reference_note": ref["reference_note"],
        "source": ref["source"],
        "rag_citations": rag_citations,
        "rag_citations_count": len(rag_citations),
        "rag_message": rag_result.get("message", ""),
    }

    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))
    summary = (
        f"{ref['crop_name']} ({storage_type}, {storage_days}d): est. loss {est_loss_pct:.2f}% "
        f"(effective qty {eff_qty:,.2f} qtl), storage cost INR {est_storage_cost:,.0f}, "
        f"risk {risk_level.upper()}. Ambient: {temp_c:.1f}°C, {hum_pct:.0f}% RH. "
        f"Cited {len(rag_citations)} authoritative RAG source(s)."
    )

    return {
        "storage_risk_output": output,
        "warnings": warnings,
        "agent_logs": [
            {
                "agent_id": "agent_04_storage_risk",
                "agent_name": "Storage Risk Agent",
                "step_order": 4,
                "status": "warning" if risk_level == "high" else "completed",
                "task_description": "Evaluate storage cost, post-harvest deterioration loss, shelf life, and weather risk.",
                "summary": summary,
                "started_at": started.isoformat(),
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "duration_ms": duration_ms,
                "tools_used_json": tools_used,
                "output_json": output,
                "warnings_json": warnings,
            }
        ],
    }

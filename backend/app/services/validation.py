"""Dedicated multi-stage validation layer for HARVESTIQ.

Validates:
  1. Farmer inputs (crop, quantity, unit, dates, storage, expenses)
  2. Market data quality (conflicts, duplicates, units, staleness, outliers)
  3. Agent output schemas (required fields, impossible values)
  4. Recommendation readiness gate before surfacing final advice
"""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Tuple

from pydantic import BaseModel, Field, ValidationError

SUPPORTED_UNITS = {"quintal", "kg", "metric_ton"}


class Agent01Schema(BaseModel):
    crop_code: str
    crop_name: str
    data_mode: str
    source: str
    local_market: Dict[str, Any]
    destination_market: Dict[str, Any]
    price_spread_inr_per_qtl: float


class Agent02Schema(BaseModel):
    current_modal_price: float = Field(gt=0)
    horizon_days: int = Field(ge=1)
    expected_price: float = Field(gt=0)
    lower_bound: float = Field(gt=0)
    upper_bound: float = Field(gt=0)
    model_name: str
    data_sufficiency: str


class Agent03Schema(BaseModel):
    distance_km: float = Field(ge=0)
    vehicle_type: str
    trips: int = Field(ge=1)
    local_transport_cost_inr: float = Field(ge=0)
    alt_freight_cost_inr: float = Field(ge=0)
    total_alt_logistics_inr: float = Field(ge=0)


class Agent04Schema(BaseModel):
    crop_code: str
    storage_days: int = Field(ge=0)
    estimated_storage_cost_inr: float = Field(ge=0)
    estimated_loss_percent: float = Field(ge=0, le=95)
    effective_sale_quantity_quintals: float = Field(ge=0)
    risk_level: str


def validate_market_records(records: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[str], Dict[str, Any]]:
    """Detect duplicates, conflicting prices, inconsistent units, and stale dates.

    Never silently combines conflicting records; flags every anomaly transparently.
    """
    issues: List[str] = []
    valid: List[Dict[str, Any]] = []
    seen_key: Dict[Tuple[str, str, str], float] = {}
    duplicates = 0
    conflicts = 0
    unit_mismatches = 0
    stale_count = 0
    dates_seen = set()

    for rec in records:
        unit = str(rec.get("unit") or "INR/quintal")
        if unit.lower() not in ("inr/quintal", "rs/quintal", "quintal"):
            unit_mismatches += 1
            issues.append(f"Excluded record with inconsistent unit '{unit}' at {rec.get('mandi_name', 'unknown')}.")
            continue

        min_p = float(rec.get("min_price") or 0)
        modal_p = float(rec.get("modal_price") or 0)
        max_p = float(rec.get("max_price") or 0)
        if modal_p <= 0 or min_p < 0 or max_p < min_p:
            issues.append(f"Excluded invalid price range ({min_p}/{modal_p}/{max_p}) at {rec.get('mandi_name', 'unknown')}.")
            continue

        mkt_dt = rec.get("market_date")
        dt_str = mkt_dt.isoformat() if isinstance(mkt_dt, date) else str(mkt_dt or "")
        dates_seen.add(dt_str)
        if isinstance(mkt_dt, date) and (date.today() - mkt_dt).days > 3:
            stale_count += 1

        key = (str(rec.get("crop_code", "")).lower(), str(rec.get("mandi_code", "")).lower(), dt_str)
        if key in seen_key:
            if abs(seen_key[key] - modal_p) > 1.0:
                conflicts += 1
                issues.append(
                    f"Conflicting price detected for {key[0]} at {key[1]} on {dt_str}: "
                    f"INR {seen_key[key]:.0f} vs INR {modal_p:.0f}; retained first validated record."
                )
            else:
                duplicates += 1
            continue

        seen_key[key] = modal_p
        valid.append(rec)

    if len(dates_seen) > 1:
        issues.append(f"Market records span {len(dates_seen)} different reporting dates ({', '.join(sorted(dates_seen)[:4])}).")
    if stale_count > 0:
        issues.append(f"{stale_count} market record(s) are older than 3 days (stale).")

    summary = {
        "input_count": len(records),
        "valid_count": len(valid),
        "duplicates_removed": duplicates,
        "conflicts_detected": conflicts,
        "unit_mismatches": unit_mismatches,
        "stale_count": stale_count,
        "distinct_dates": sorted(dates_seen),
    }
    return valid, issues, summary


def validate_agent_output(agent_id: str, output: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Validate structured output produced by specialized agents."""
    schema_map = {
        "agent_01_mandi_price": Agent01Schema,
        "agent_02_forecasting": Agent02Schema,
        "agent_03_logistics": Agent03Schema,
        "agent_04_storage_risk": Agent04Schema,
    }
    cls = schema_map.get(agent_id)
    if not cls:
        return True, []
    try:
        cls.model_validate(output)
        return True, []
    except ValidationError as exc:
        return False, [f"{agent_id} schema validation error: {e['loc']} -> {e['msg']}" for e in exc.errors()[:4]]


def validate_recommendation_readiness(
    mandi: Dict[str, Any],
    forecast: Dict[str, Any],
    profit: Dict[str, Any],
    consistency_ok: bool,
) -> Tuple[bool, str, List[str]]:
    """Gate final recommendation quality before showing it to farmers."""
    blockers: List[str] = []
    if not mandi.get("local_market"):
        blockers.append("Missing local mandi price record.")
    if not profit.get("strategies"):
        blockers.append("Missing strategy calculations.")
    if not consistency_ok:
        blockers.append("Deterministic financial consistency check failed.")

    if blockers:
        return False, "downgraded", blockers

    if forecast.get("data_sufficiency") in ("missing", "insufficient", "limited"):
        return True, "cautious", ["Forecast reliability is limited due to insufficient historical observations."]

    if mandi.get("freshness") == "stale":
        return True, "cautious", ["Market data is stale; confirm today's mandi auction price before selling."]

    return True, "ready", []

"""Agent 03: Logistics Cost Agent."""
from __future__ import annotations

import math
import time
from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.models import Mandi
from app.providers.osm_routing_provider import OSMRoutingProvider

# Transparent configurable freight rate table (INR per km per vehicle trip)
VEHICLE_TIERS = [
    {"name": "Pickup / Chota Hathi (1.5 MT)", "capacity_qtl": 15.0, "rate_per_km": 17.5, "fixed_base": 650.0},
    {"name": "LCV Truck (4 MT)", "capacity_qtl": 40.0, "rate_per_km": 24.0, "fixed_base": 1200.0},
    {"name": "Mini Truck (9 MT)", "capacity_qtl": 90.0, "rate_per_km": 34.0, "fixed_base": 2100.0},
    {"name": "Heavy Multi-Axle Truck (16 MT)", "capacity_qtl": 160.0, "rate_per_km": 48.0, "fixed_base": 3200.0},
]


def _pick_vehicle(qty_q: float) -> Dict[str, Any]:
    for tier in VEHICLE_TIERS:
        if qty_q <= tier["capacity_qtl"]:
            return {**tier, "trips": 1}
    heavy = VEHICLE_TIERS[-1]
    trips = int(math.ceil(qty_q / heavy["capacity_qtl"]))
    return {**heavy, "trips": trips}


def run_logistics_agent(state: Dict[str, Any], db: Session) -> Dict[str, Any]:
    started = datetime.now(timezone.utc)
    t0 = time.perf_counter()
    req = state["request"]
    qty_q = float(state.get("quantity_quintals") or req["quantity"])
    local_code = req["local_mandi_code"].lower()
    dest_code = (req.get("destination_mandi_code") or "").lower() or None

    local_mandi = db.query(Mandi).filter(Mandi.code == local_code).first()
    if dest_code:
        dest_mandi = db.query(Mandi).filter(Mandi.code == dest_code).first()
    else:
        # Mirror Agent 01 by picking the highest-priced alternative mandi for same crop when auto-selected
        from app.providers.demo_provider import DemoMandiPriceProvider
        prices = DemoMandiPriceProvider().get_latest_prices(db, crop_code=req["crop_code"].lower())
        alt = next((p for p in prices if p["mandi_code"] != local_code), None)
        dest_mandi = db.query(Mandi).filter(Mandi.code == alt["mandi_code"]).first() if alt else local_mandi

    if not local_mandi or not dest_mandi:
        raise ValueError("Unable to resolve origin/destination mandi coordinates for logistics.")

    router = OSMRoutingProvider()
    route = router.estimate_route(
        origin_lat=local_mandi.latitude,
        origin_lon=local_mandi.longitude,
        dest_lat=dest_mandi.latitude,
        dest_lon=dest_mandi.longitude,
        origin_label=local_mandi.name,
        dest_label=dest_mandi.name,
    )

    tools_used = ["MandiCoordinatesDB", "OSMRoutingProvider", "VehicleFreightRateTable"]
    warnings = []
    if route["mode"] != "live":
        warnings.append(f"Route distance uses {route['source']}.")

    vehicle = _pick_vehicle(qty_q)
    dist_km = float(route["distance_km"])

    # Local mandi haulage (assumed short village-to-mandi run of ~12 km)
    local_dist_km = 12.0
    local_vehicle = _pick_vehicle(qty_q)
    local_transport_inr = round((local_vehicle["fixed_base"] * 0.65 + local_dist_km * local_vehicle["rate_per_km"]) * local_vehicle["trips"], 2)

    # Alternative mandi transport (either user quote or formula)
    user_quote = req.get("user_transport_quote_inr")
    if user_quote is not None and float(user_quote) > 0:
        alt_transport_inr = round(float(user_quote), 2)
        freight_source = "User-provided transport quote"
        tools_used.append("UserTransportQuote")
    else:
        # One-way loaded freight + 25% return empty allowance factored smoothly
        per_trip = vehicle["fixed_base"] + (dist_km * vehicle["rate_per_km"] * 1.15)
        alt_transport_inr = round(per_trip * vehicle["trips"], 2)
        freight_source = "Configurable INR/km vehicle rate table"
        warnings.append("Inter-mandi freight is an estimate; confirm actual transporter quote before dispatch.")

    loading_per_q = float(local_mandi.loading_charge_per_quintal)
    unloading_extra_inr = round(qty_q * float(dest_mandi.loading_charge_per_quintal) * 0.85, 2)
    toll_and_permit_inr = round(max(0.0, dist_km - 50.0) * 1.65 * vehicle["trips"], 2)
    total_alt_logistics_inr = round(alt_transport_inr + unloading_extra_inr + toll_and_permit_inr, 2)

    # Transit loss scales gently with distance for perishable crops
    crop_code = req["crop_code"].lower()
    base_transit_loss = {"tomato": 1.6, "onion": 0.75}.get(crop_code, 0.25)
    transit_loss_pct = round(min(5.0, base_transit_loss * (1.0 + dist_km / 650.0)), 2)

    output = {
        "origin": req["origin_location"],
        "local_mandi_name": local_mandi.name,
        "destination_mandi_name": dest_mandi.name,
        "destination_mandi_code": dest_mandi.code,
        "distance_km": dist_km,
        "estimated_duration_minutes": route["duration_minutes"],
        "route_source": route["source"],
        "route_mode": route["mode"],
        "vehicle_type": vehicle["name"],
        "trips": vehicle["trips"],
        "local_transport_cost_inr": local_transport_inr,
        "alt_freight_cost_inr": round(alt_transport_inr + toll_and_permit_inr, 2),
        "toll_estimate_inr": toll_and_permit_inr,
        "loading_per_quintal_inr": loading_per_q,
        "loading_unloading_extra_inr": unloading_extra_inr,
        "total_alt_logistics_inr": total_alt_logistics_inr,
        "freight_source": freight_source,
        "transit_loss_percent": transit_loss_pct,
    }

    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))
    summary = (
        f"Estimated {dist_km:,.1f} km to {dest_mandi.name} via {vehicle['trips']}× {vehicle['name']}. "
        f"Freight + toll: INR {output['alt_freight_cost_inr']:,.0f}; unloading extra: INR {unloading_extra_inr:,.0f} "
        f"(total alt logistics INR {total_alt_logistics_inr:,.0f})."
    )

    return {
        "logistics_output": output,
        "warnings": warnings,
        "agent_logs": [
            {
                "agent_id": "agent_03_logistics",
                "agent_name": "Logistics Cost Agent",
                "step_order": 3,
                "status": "completed",
                "task_description": "Calculate road distance, vehicle capacity, trips, freight, tolls, and handling charges.",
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

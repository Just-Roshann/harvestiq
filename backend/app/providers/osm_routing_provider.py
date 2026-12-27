"""OpenStreetMap OSRM routing provider with transparent Haversine road-factor fallback."""
from __future__ import annotations

import math
from typing import Any, Dict

import httpx

from app.config import get_settings
from app.providers.base import RoutingProvider


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class OSMRoutingProvider(RoutingProvider):
    """Uses public OSRM API when reachable; otherwise applies a 1.28x highway road-factor estimate."""

    def estimate_route(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
        origin_label: str,
        dest_label: str,
    ) -> Dict[str, Any]:
        settings = get_settings()
        straight_km = haversine_km(origin_lat, origin_lon, dest_lat, dest_lon)
        if straight_km < 1.0:
            return {
                "origin": origin_label,
                "destination": dest_label,
                "distance_km": 12.0,
                "duration_minutes": 28.0,
                "source": "Local mandi radius assumption (12 km default)",
                "mode": "estimated",
            }

        try:
            url = f"{settings.osrm_base_url.rstrip('/')}/route/v1/driving/{origin_lon},{origin_lat};{dest_lon},{dest_lat}"
            with httpx.Client(timeout=4.5) as client:
                resp = client.get(url, params={"overview": "false"})
                resp.raise_for_status()
                data = resp.json()
            if data.get("code") == "Ok" and data.get("routes"):
                route = data["routes"][0]
                return {
                    "origin": origin_label,
                    "destination": dest_label,
                    "distance_km": round(float(route["distance"]) / 1000.0, 1),
                    "duration_minutes": round(float(route["duration"]) / 60.0, 0),
                    "source": "OpenStreetMap OSRM Live Routing",
                    "mode": "live",
                }
        except Exception:
            pass

        # Transparent fallback: Indian highway winding factor ~1.28x great-circle distance
        est_km = round(max(12.0, straight_km * 1.28), 1)
        est_min = round((est_km / 42.0) * 60.0, 0)  # avg freight truck speed 42 km/h
        return {
            "origin": origin_label,
            "destination": dest_label,
            "distance_km": est_km,
            "duration_minutes": est_min,
            "source": "Haversine x 1.28 Road Factor Estimate (OSRM offline)",
            "mode": "estimated",
        }

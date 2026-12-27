"""Open-Meteo public weather context adapter with seasonal fallback for storage risk assessment."""
from __future__ import annotations

from typing import Any, Dict

import httpx

from app.config import get_settings
from app.providers.base import WeatherContextProvider


class OpenMeteoWeatherProvider(WeatherContextProvider):
    """Fetches current temperature & relative humidity without requiring an API key."""

    def get_ambient_conditions(
        self,
        latitude: float,
        longitude: float,
        location_label: str,
    ) -> Dict[str, Any]:
        settings = get_settings()
        if settings.open_meteo_enabled:
            try:
                url = "https://api.open-meteo.com/v1/forecast"
                params = {
                    "latitude": latitude,
                    "longitude": longitude,
                    "current": "temperature_2m,relative_humidity_2m",
                    "timezone": "Asia/Kolkata",
                }
                with httpx.Client(timeout=4.0) as client:
                    resp = client.get(url, params=params)
                    resp.raise_for_status()
                    data = resp.json()
                cur = data.get("current", {})
                if "temperature_2m" in cur and "relative_humidity_2m" in cur:
                    return {
                        "location": location_label,
                        "temperature_c": float(cur["temperature_2m"]),
                        "humidity_pct": float(cur["relative_humidity_2m"]),
                        "source": "Open-Meteo Live Weather Context",
                        "mode": "live",
                    }
            except Exception:
                pass

        # Honest seasonal norm fallback (Indian post-harvest mild dry baseline)
        return {
            "location": location_label,
            "temperature_c": 26.5,
            "humidity_pct": 54.0,
            "source": "Regional Seasonal Norm Baseline (Weather API offline)",
            "mode": "demo",
        }

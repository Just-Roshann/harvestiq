"""Real Open Government Data India (data.gov.in / Agmarknet) API adapter.

Uses resource ID `9ef84268-d588-465a-a308-a864a43d0070` for Current Daily Price
of Various Commodities from Various Markets (Mandi). Requires DATA_GOV_IN_API_KEY.
Gracefully falls back to clearly labelled DemoMandiPriceProvider if unconfigured or unreachable.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.providers.base import MandiPriceProvider
from app.providers.demo_provider import DemoMandiPriceProvider


class DataGovInMandiProvider(MandiPriceProvider):
    BASE_URL = "https://api.data.gov.in/resource"

    def __init__(self) -> None:
        self._fallback = DemoMandiPriceProvider()

    def get_latest_prices(
        self,
        db: Session,
        crop_code: Optional[str] = None,
        state: Optional[str] = None,
        mandi_code: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        settings = get_settings()
        if not settings.datagovin_configured or settings.data_mode != "live":
            return self._fallback.get_latest_prices(db, crop_code=crop_code, state=state, mandi_code=mandi_code)

        url = f"{self.BASE_URL}/{settings.data_gov_in_resource_id}"
        params: Dict[str, Any] = {
            "api-key": settings.data_gov_in_api_key,
            "format": "json",
            "limit": 100,
        }
        if crop_code:
            params["filters[commodity]"] = crop_code.capitalize()
        if state:
            params["filters[state]"] = state

        try:
            with httpx.Client(timeout=8.0) as client:
                resp = client.get(url, params=params)
                resp.raise_for_status()
                payload = resp.json()
            records = payload.get("records", [])
            if not records:
                return self._fallback.get_latest_prices(db, crop_code=crop_code, state=state, mandi_code=mandi_code)

            now = datetime.now(timezone.utc)
            results: List[Dict[str, Any]] = []
            for idx, rec in enumerate(records):
                try:
                    raw_dt = str(rec.get("arrival_date", ""))
                    market_dt = datetime.strptime(raw_dt, "%d/%m/%Y").date() if "/" in raw_dt else date.today()
                except ValueError:
                    market_dt = date.today()

                results.append(
                    {
                        "id": idx + 100000,
                        "crop_code": (rec.get("commodity") or crop_code or "unknown").lower(),
                        "crop_name": rec.get("commodity") or "Unknown",
                        "crop_name_hi": rec.get("commodity") or "Unknown",
                        "mandi_code": (rec.get("market") or "mandi").lower().replace(" ", "_"),
                        "mandi_name": rec.get("market") or "Unknown Mandi",
                        "district": rec.get("district") or "",
                        "state": rec.get("state") or "",
                        "variety": rec.get("variety") or "Standard",
                        "min_price": float(rec.get("min_price") or 0),
                        "max_price": float(rec.get("max_price") or 0),
                        "modal_price": float(rec.get("modal_price") or 0),
                        "unit": "INR/quintal",
                        "market_date": market_dt,
                        "arrivals_quintals": None,
                        "source": "data.gov.in (Agmarknet Live API)",
                        "data_mode": "live",
                        "data_quality": "live_api",
                        "fetched_at": now,
                    }
                )
            return results
        except Exception:
            # Honest fallback to labelled demo provider
            return self._fallback.get_latest_prices(db, crop_code=crop_code, state=state, mandi_code=mandi_code)

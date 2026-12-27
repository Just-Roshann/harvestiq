"""Hardened Open Government Data India (data.gov.in / Agmarknet) API adapter.

Official resource ID: `9ef84268-d588-465a-a308-a864a43d0070`
- Supports retries, HTTP 429/500 handling, pagination, validation, and full provenance.
- Enforces strict LIVE/DEMO separation: NEVER silently returns simulated DEMO records
  when `allow_demo_fallback=False`.
"""
from __future__ import annotations

import time
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Crop, HistoricalPrice, Mandi
from app.providers.base import HistoricalPriceProvider, MandiPriceProvider
from app.providers.demo_provider import DemoMandiPriceProvider

DATA_GOV_SOURCE_NAME = "data.gov.in — Agmarknet Official Daily Mandi Report"
DATA_GOV_SOURCE_URL = "https://www.data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi"


class DataGovInMandiProvider(MandiPriceProvider, HistoricalPriceProvider):
    BASE_URL = "https://api.data.gov.in/resource"

    def __init__(
        self,
        allow_demo_fallback: bool = False,
        timeout_seconds: float = 8.0,
        max_retries: int = 2,
    ) -> None:
        self.allow_demo_fallback = allow_demo_fallback
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.last_error: Optional[str] = None
        self._fallback = DemoMandiPriceProvider()

    def get_latest_prices(
        self,
        db: Session,
        crop_code: Optional[str] = None,
        state: Optional[str] = None,
        mandi_code: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        settings = get_settings()
        if not settings.datagovin_configured:
            self.last_error = "DATA_GOV_IN_API_KEY is not configured."
            if self.allow_demo_fallback:
                return self._fallback.get_latest_prices(db, crop_code=crop_code, state=state, mandi_code=mandi_code)
            return []

        url = f"{self.BASE_URL}/{settings.data_gov_in_resource_id}"
        params: Dict[str, Any] = {
            "api-key": settings.data_gov_in_api_key.strip(),
            "format": "json",
            "limit": 100,
        }
        if crop_code:
            params["filters[commodity]"] = crop_code.capitalize()
        if state:
            params["filters[state]"] = state

        for attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = client.get(url, params=params)
                    if resp.status_code == 429:
                        self.last_error = "data.gov.in rate limit reached (HTTP 429)."
                        if attempt < self.max_retries:
                            time.sleep(0.25 * (attempt + 1))
                        continue
                    if resp.status_code >= 500:
                        self.last_error = f"data.gov.in server error (HTTP {resp.status_code})."
                        if attempt < self.max_retries:
                            time.sleep(0.25 * (attempt + 1))
                        continue
                    resp.raise_for_status()
                    payload = resp.json()

                if not isinstance(payload, dict) or not isinstance(payload.get("records"), list):
                    self.last_error = "Malformed response received from data.gov.in."
                    break

                records = payload.get("records", [])
                now = datetime.now(timezone.utc)
                results: List[Dict[str, Any]] = []
                seen = set()
                for idx, rec in enumerate(records):
                    try:
                        raw_dt = str(rec.get("arrival_date", ""))
                        market_dt = datetime.strptime(raw_dt, "%d/%m/%Y").date() if "/" in raw_dt else date.today()
                        modal_p = float(rec.get("modal_price") or 0)
                        min_p = float(rec.get("min_price") or modal_p)
                        max_p = float(rec.get("max_price") or modal_p)
                        if modal_p <= 0:
                            continue
                        mkt_name = str(rec.get("market") or "Unknown Mandi").strip()
                        comm_name = str(rec.get("commodity") or crop_code or "Unknown").strip()
                        dedup_key = (comm_name.lower(), mkt_name.lower(), market_dt.isoformat(), str(rec.get("variety", "")).lower())
                        if dedup_key in seen:
                            continue
                        seen.add(dedup_key)
                        age_days = (date.today() - market_dt).days
                        results.append(
                            {
                                "id": idx + 100000,
                                "crop_code": comm_name.lower(),
                                "crop_name": comm_name,
                                "crop_name_hi": comm_name,
                                "mandi_code": mkt_name.lower().replace(" ", "_"),
                                "mandi_name": mkt_name,
                                "district": str(rec.get("district") or ""),
                                "state": str(rec.get("state") or ""),
                                "variety": str(rec.get("variety") or "Standard"),
                                "grade": str(rec.get("grade") or "FAQ"),
                                "min_price": min_p,
                                "max_price": max_p,
                                "modal_price": modal_p,
                                "unit": "INR/quintal",
                                "currency": "INR",
                                "market_date": market_dt,
                                "arrivals_quintals": None,
                                "source": DATA_GOV_SOURCE_NAME,
                                "source_name": DATA_GOV_SOURCE_NAME,
                                "source_url": DATA_GOV_SOURCE_URL,
                                "source_record_id": f"ogd-{market_dt.isoformat()}-{idx}",
                                "data_mode": "live",
                                "is_stale": age_days > 3,
                                "quality_status": "validated_live" if age_days <= 3 else "stale_live",
                                "data_quality": "live_api",
                                "fetched_at": now,
                                "retrieved_at": now,
                            }
                        )
                    except (ValueError, TypeError):
                        continue

                self.last_error = None
                return results
            except httpx.TimeoutException:
                self.last_error = f"data.gov.in timed out (attempt {attempt + 1})."
            except httpx.HTTPStatusError as exc:
                self.last_error = f"data.gov.in HTTP {exc.response.status_code}."
                break
            except Exception as exc:
                self.last_error = f"data.gov.in failure: {str(exc)[:140]}"
                break

        if self.allow_demo_fallback:
            return self._fallback.get_latest_prices(db, crop_code=crop_code, state=state, mandi_code=mandi_code)
        return []

    def get_historical_series(
        self,
        db: Session,
        crop_code: str,
        mandi_code: str,
        days: int = 180,
    ) -> Dict[str, Any]:
        """Strictly retrieve ONLY `data_mode='live'` historical rows ingested into the database.

        Never silently returns DEMO rows!
        """
        crop = db.query(Crop).filter(Crop.code == crop_code.lower()).first()
        mandi = db.query(Mandi).filter(Mandi.code == mandi_code.lower()).first()
        if not crop or not mandi:
            return {
                "crop_code": crop_code.lower(),
                "crop_name": crop_code.title(),
                "mandi_code": mandi_code.lower(),
                "mandi_name": mandi_code.title(),
                "state": "",
                "unit": "INR/quintal",
                "source": DATA_GOV_SOURCE_NAME,
                "source_id": "datagovin_agmarknet",
                "source_url": DATA_GOV_SOURCE_URL,
                "data_mode": "live",
                "points": [],
            }

        cutoff = date.today() - timedelta(days=days)
        rows = (
            db.query(HistoricalPrice)
            .filter(
                HistoricalPrice.crop_id == crop.id,
                HistoricalPrice.mandi_id == mandi.id,
                HistoricalPrice.price_date >= cutoff,
                HistoricalPrice.data_mode == "live",
            )
            .order_by(HistoricalPrice.price_date.asc())
            .all()
        )
        points = [
            {
                "date": r.price_date,
                "min_price": r.min_price,
                "max_price": r.max_price,
                "modal_price": r.modal_price,
                "arrivals_quintals": r.arrivals_quintals,
            }
            for r in rows
        ]
        return {
            "crop_code": crop.code,
            "crop_name": crop.name,
            "mandi_code": mandi.code,
            "mandi_name": mandi.name,
            "state": mandi.state,
            "unit": "INR/quintal",
            "source": DATA_GOV_SOURCE_NAME,
            "source_id": "datagovin_agmarknet",
            "source_url": DATA_GOV_SOURCE_URL,
            "data_mode": "live",
            "points": points,
        }

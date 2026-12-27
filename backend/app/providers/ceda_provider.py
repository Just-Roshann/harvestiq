"""Real CEDA Agri Market Data API adapter (Centre for Economic Data & Analysis, Ashoka University).

Documentation: https://api.ceda.ashoka.edu.in/documentation/
Terms & Conditions: https://ceda.ifre.org.in/api-terms-conditions/
Mandatory attribution: 'CEDA Agri Market Data (CEDA-AMD), Centre for Economic Data & Analysis, Ashoka University'
Non-commercial academic/research usage only. Requires OTP-verified CEDA_API_KEY.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.providers.base import HistoricalPriceProvider, MandiPriceProvider

CEDA_BASE_URL = "https://api.ceda.ashoka.edu.in/v1"
CEDA_ATTRIBUTION = "CEDA Agri Market Data (CEDA-AMD), Centre for Economic Data & Analysis, Ashoka University"
CEDA_SOURCE_URL = "https://api.ceda.ashoka.edu.in/documentation/"


class CEDAProvider(MandiPriceProvider, HistoricalPriceProvider):
    """Official CEDA Agri Market Data API client with retry handling and strict provenance."""

    def __init__(self, timeout_seconds: float = 10.0, max_retries: int = 2) -> None:
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.last_error: Optional[str] = None

    def _headers(self) -> Dict[str, str]:
        settings = get_settings()
        return {
            "Authorization": f"Bearer {settings.ceda_api_key.strip()}",
            "Accept": "application/json",
            "User-Agent": "HARVESTIQ-Capstone/2.0",
        }

    def _request(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        settings = get_settings()
        if not settings.ceda_configured:
            self.last_error = "CEDA_API_KEY is not configured."
            return None

        url = f"{CEDA_BASE_URL}{path}"
        for attempt in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    resp = (
                        client.post(url, headers=self._headers(), json=payload or {})
                        if method == "POST"
                        else client.get(url, headers=self._headers())
                    )
                    if resp.status_code == 429:
                        self.last_error = "CEDA API rate limit reached (HTTP 429)."
                        continue
                    if resp.status_code >= 500:
                        self.last_error = f"CEDA API server error (HTTP {resp.status_code})."
                        continue
                    resp.raise_for_status()
                    data = resp.json()
                    if isinstance(data, dict):
                        self.last_error = None
                        return data
                    self.last_error = "CEDA API returned unexpected non-object JSON."
                    return None
            except httpx.TimeoutException:
                self.last_error = f"CEDA API request timed out (attempt {attempt + 1})."
            except httpx.HTTPStatusError as exc:
                self.last_error = f"CEDA API HTTP {exc.response.status_code}."
                break
            except Exception as exc:
                self.last_error = f"CEDA API error: {str(exc)[:140]}"
                break
        return None

    def get_latest_prices(
        self,
        db: Session,
        crop_code: Optional[str] = None,
        state: Optional[str] = None,
        mandi_code: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        end_dt = date.today()
        start_dt = end_dt - timedelta(days=7)
        body: Dict[str, Any] = {
            "from_date": start_dt.isoformat(),
            "to_date": end_dt.isoformat(),
            "calculation_type": "d",
        }
        data = self._request("POST", "/agmarknet/prices", body)
        if not data or not isinstance(data.get("output"), dict):
            return []
        rows = data["output"].get("data") or []
        now = datetime.now(timezone.utc)
        out: List[Dict[str, Any]] = []
        for idx, rec in enumerate(rows):
            try:
                mkt_dt = date.fromisoformat(str(rec.get("date", end_dt.isoformat()))[:10])
                modal_p = float(rec.get("modal_price") or 0)
                if modal_p <= 0:
                    continue
                age_days = (date.today() - mkt_dt).days
                out.append(
                    {
                        "id": idx + 200000,
                        "crop_code": (crop_code or str(rec.get("commodity_name", "unknown"))).lower(),
                        "crop_name": str(rec.get("commodity_name") or crop_code or "Unknown"),
                        "crop_name_hi": str(rec.get("commodity_name") or crop_code or "Unknown"),
                        "mandi_code": str(rec.get("market_name") or "market").lower().replace(" ", "_"),
                        "mandi_name": str(rec.get("market_name") or "Unknown Market"),
                        "district": str(rec.get("district_name") or ""),
                        "state": str(rec.get("state_name") or state or ""),
                        "variety": str(rec.get("variety") or "Standard"),
                        "grade": str(rec.get("grade") or "FAQ"),
                        "min_price": float(rec.get("min_price") or modal_p),
                        "max_price": float(rec.get("max_price") or modal_p),
                        "modal_price": modal_p,
                        "unit": "INR/quintal",
                        "currency": "INR",
                        "market_date": mkt_dt,
                        "arrivals_quintals": None,
                        "source": CEDA_ATTRIBUTION,
                        "source_name": CEDA_ATTRIBUTION,
                        "source_url": CEDA_SOURCE_URL,
                        "source_record_id": str(rec.get("id") or f"ceda-{idx}"),
                        "data_mode": "live",
                        "is_stale": age_days > 3,
                        "quality_status": "validated_live" if age_days <= 3 else "stale_live",
                        "data_quality": "live_ceda_api",
                        "fetched_at": now,
                        "retrieved_at": now,
                    }
                )
            except Exception:
                continue
        return out

    def get_historical_series(
        self,
        db: Session,
        crop_code: str,
        mandi_code: str,
        days: int = 180,
    ) -> Dict[str, Any]:
        end_dt = date.today()
        start_dt = end_dt - timedelta(days=days)
        data = self._request(
            "POST",
            "/agmarknet/prices",
            {"from_date": start_dt.isoformat(), "to_date": end_dt.isoformat(), "calculation_type": "d"},
        )
        rows = (data or {}).get("output", {}).get("data") or [] if isinstance(data, dict) else []
        points = []
        for rec in rows:
            try:
                dt = date.fromisoformat(str(rec.get("date"))[:10])
                modal_p = float(rec.get("modal_price") or 0)
                if modal_p <= 0:
                    continue
                points.append(
                    {
                        "date": dt,
                        "min_price": float(rec.get("min_price") or modal_p),
                        "max_price": float(rec.get("max_price") or modal_p),
                        "modal_price": modal_p,
                        "arrivals_quintals": None,
                    }
                )
            except Exception:
                continue
        return {
            "crop_code": crop_code.lower(),
            "crop_name": crop_code.title(),
            "mandi_code": mandi_code.lower(),
            "mandi_name": mandi_code.title(),
            "state": "",
            "unit": "INR/quintal",
            "source": CEDA_ATTRIBUTION,
            "source_id": "ceda_ashoka_agmarknet",
            "source_url": CEDA_SOURCE_URL,
            "data_mode": "live",
            "points": points,
        }

"""Offline-first labelled DEMO mandi and historical price provider backed by SQLite."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from app.models import CommodityPrice, Crop, HistoricalPrice, Mandi
from app.providers.base import HistoricalPriceProvider, MandiPriceProvider


class DemoMandiPriceProvider(MandiPriceProvider, HistoricalPriceProvider):
    """Queries clearly labelled simulated demo records stored locally in SQLite."""

    def get_latest_prices(
        self,
        db: Session,
        crop_code: Optional[str] = None,
        state: Optional[str] = None,
        mandi_code: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = (
            db.query(CommodityPrice)
            .join(Crop, CommodityPrice.crop_id == Crop.id)
            .join(Mandi, CommodityPrice.mandi_id == Mandi.id)
            .options(joinedload(CommodityPrice.crop), joinedload(CommodityPrice.mandi))
        )
        if crop_code:
            query = query.filter(Crop.code == crop_code.lower())
        if state:
            query = query.filter(Mandi.state.ilike(f"%{state}%"))
        if mandi_code:
            query = query.filter(Mandi.code == mandi_code.lower())

        rows = query.order_by(CommodityPrice.modal_price.desc()).all()
        return [
            {
                "id": r.id,
                "crop_code": r.crop.code,
                "crop_name": r.crop.name,
                "crop_name_hi": r.crop.name_hi,
                "mandi_code": r.mandi.code,
                "mandi_name": r.mandi.name,
                "district": r.mandi.district,
                "state": r.mandi.state,
                "variety": r.variety,
                "min_price": r.min_price,
                "max_price": r.max_price,
                "modal_price": r.modal_price,
                "unit": r.unit,
                "market_date": r.market_date,
                "arrivals_quintals": r.arrivals_quintals,
                "source": r.source,
                "data_mode": r.data_mode,
                "data_quality": r.data_quality,
                "fetched_at": r.fetched_at,
            }
            for r in rows
        ]

    def get_historical_series(
        self,
        db: Session,
        crop_code: str,
        mandi_code: str,
        days: int = 180,
    ) -> Dict[str, Any]:
        crop = db.query(Crop).filter(Crop.code == crop_code.lower()).first()
        mandi = db.query(Mandi).filter(Mandi.code == mandi_code.lower()).first()
        if not crop or not mandi:
            return {"points": [], "source": "unavailable", "data_mode": "demo", "crop": crop, "mandi": mandi}

        cutoff = date.today() - timedelta(days=days)
        rows = (
            db.query(HistoricalPrice)
            .filter(
                HistoricalPrice.crop_id == crop.id,
                HistoricalPrice.mandi_id == mandi.id,
                HistoricalPrice.price_date >= cutoff,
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
            "source": "HARVESTIQ Simulated Historical Series (DEMO)",
            "data_mode": "demo",
            "points": points,
        }

"""Dedicated market-data ingestion pipeline with normalization, dedup, validation & provenance."""
from __future__ import annotations

import csv
import io
from datetime import date, datetime, timezone
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models import CommodityPrice, Crop, HistoricalPrice, Mandi
from app.services.validation import validate_market_records


def ingest_market_records(
    db: Session,
    records: List[Dict[str, Any]],
    data_mode: str = "live",
    source_name: str = "Official CSV Ingestion",
) -> Dict[str, Any]:
    """Validate, deduplicate, and persist market records cleanly into CommodityPrice + HistoricalPrice."""
    valid, issues, summary = validate_market_records(records)
    inserted_prices = 0
    inserted_hist = 0
    now = datetime.now(timezone.utc)

    for rec in valid:
        crop = db.query(Crop).filter(Crop.code == str(rec["crop_code"]).lower()).first()
        mandi = db.query(Mandi).filter(Mandi.code == str(rec["mandi_code"]).lower()).first()
        if not crop or not mandi:
            issues.append(f"Skipped unmapped crop/mandi: {rec.get('crop_code')} / {rec.get('mandi_code')}")
            continue

        mkt_dt = rec["market_date"] if isinstance(rec["market_date"], date) else date.fromisoformat(str(rec["market_date"])[:10])

        existing_p = (
            db.query(CommodityPrice)
            .filter(
                CommodityPrice.crop_id == crop.id,
                CommodityPrice.mandi_id == mandi.id,
                CommodityPrice.market_date == mkt_dt,
                CommodityPrice.data_mode == data_mode,
            )
            .first()
        )
        if not existing_p:
            db.add(
                CommodityPrice(
                    crop_id=crop.id,
                    mandi_id=mandi.id,
                    variety=str(rec.get("variety") or crop.variety),
                    min_price=float(rec["min_price"]),
                    max_price=float(rec["max_price"]),
                    modal_price=float(rec["modal_price"]),
                    unit="INR/quintal",
                    market_date=mkt_dt,
                    arrivals_quintals=rec.get("arrivals_quintals"),
                    source=str(rec.get("source") or source_name),
                    data_mode=data_mode,
                    data_quality="validated_live" if data_mode == "live" else "validated_demo",
                    fetched_at=now,
                )
            )
            inserted_prices += 1

        existing_h = (
            db.query(HistoricalPrice)
            .filter(
                HistoricalPrice.crop_id == crop.id,
                HistoricalPrice.mandi_id == mandi.id,
                HistoricalPrice.price_date == mkt_dt,
            )
            .first()
        )
        if not existing_h:
            db.add(
                HistoricalPrice(
                    crop_id=crop.id,
                    mandi_id=mandi.id,
                    price_date=mkt_dt,
                    min_price=float(rec["min_price"]),
                    max_price=float(rec["max_price"]),
                    modal_price=float(rec["modal_price"]),
                    arrivals_quintals=rec.get("arrivals_quintals"),
                    source=str(rec.get("source") or source_name),
                    data_mode=data_mode,
                )
            )
            inserted_hist += 1

    db.commit()
    return {
        **summary,
        "inserted_prices": inserted_prices,
        "inserted_history": inserted_hist,
        "issues": issues,
        "ingested_at": now.isoformat(),
    }


def parse_agmarknet_csv(csv_text: str, source_name: str = "Official Agmarknet CSV Import") -> List[Dict[str, Any]]:
    """Parse standard data.gov.in / Agmarknet published CSV rows into normalized HARVESTIQ records."""
    reader = csv.DictReader(io.StringIO(csv_text))
    rows: List[Dict[str, Any]] = []
    for raw in reader:
        try:
            comm = (raw.get("Commodity") or raw.get("commodity") or "").strip().lower()
            mkt = (raw.get("Market") or raw.get("market") or "").strip()
            dt_raw = (raw.get("Arrival_Date") or raw.get("market_date") or raw.get("date") or "").strip()
            mkt_dt = datetime.strptime(dt_raw, "%d/%m/%Y").date() if "/" in dt_raw else date.fromisoformat(dt_raw[:10])
            rows.append(
                {
                    "crop_code": comm,
                    "mandi_code": mkt.lower().replace(" ", "_"),
                    "mandi_name": mkt,
                    "state": (raw.get("State") or raw.get("state") or "").strip(),
                    "district": (raw.get("District") or raw.get("district") or "").strip(),
                    "variety": (raw.get("Variety") or raw.get("variety") or "Standard").strip(),
                    "min_price": float(raw.get("Min Price") or raw.get("min_price") or 0),
                    "max_price": float(raw.get("Max Price") or raw.get("max_price") or 0),
                    "modal_price": float(raw.get("Modal Price") or raw.get("modal_price") or 0),
                    "unit": "INR/quintal",
                    "market_date": mkt_dt,
                    "source": source_name,
                }
            )
        except Exception:
            continue
    return rows

"""Configurable post-harvest commodity storage reference provider."""
from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.orm import Session

from app.models import Crop, StorageAssumption
from app.providers.base import StorageReferenceProvider


class DBStorageReferenceProvider(StorageReferenceProvider):
    def get_storage_reference(
        self,
        db: Session,
        crop_code: str,
        storage_type: str,
    ) -> Dict[str, Any]:
        crop = db.query(Crop).filter(Crop.code == crop_code.lower()).first()
        if crop:
            row = (
                db.query(StorageAssumption)
                .filter(
                    StorageAssumption.crop_id == crop.id,
                    StorageAssumption.storage_type == storage_type,
                )
                .first()
            )
            if row:
                return {
                    "crop_code": crop.code,
                    "crop_name": crop.name,
                    "perishability": crop.perishability,
                    "storage_type": row.storage_type,
                    "cost_per_quintal_per_month_inr": row.cost_per_quintal_per_month_inr,
                    "base_loss_rate_per_30d": row.base_loss_rate_per_30d,
                    "ideal_temp_c": row.ideal_temp_c,
                    "ideal_humidity_pct": row.ideal_humidity_pct,
                    "max_recommended_days": row.max_recommended_days,
                    "reference_note": row.reference_note,
                    "source": "HARVESTIQ Configurable Storage Reference Table (DEMO/Benchmark)",
                }

        # Conservative default fallback
        return {
            "crop_code": crop_code,
            "crop_name": crop_code.title(),
            "perishability": "medium",
            "storage_type": storage_type,
            "cost_per_quintal_per_month_inr": 30.0,
            "base_loss_rate_per_30d": 2.0,
            "ideal_temp_c": "18–25 °C",
            "ideal_humidity_pct": "50–60%",
            "max_recommended_days": 90,
            "reference_note": "Generic conservative post-harvest assumption used because crop-specific record was missing.",
            "source": "Fallback Storage Assumption",
        }

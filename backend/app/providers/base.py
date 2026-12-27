"""Abstract provider interfaces for HARVESTIQ modular data architecture."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session


class MandiPriceProvider(ABC):
    @abstractmethod
    def get_latest_prices(
        self,
        db: Session,
        crop_code: Optional[str] = None,
        state: Optional[str] = None,
        mandi_code: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Return latest mandi prices with explicit source and data_mode metadata."""


class HistoricalPriceProvider(ABC):
    @abstractmethod
    def get_historical_series(
        self,
        db: Session,
        crop_code: str,
        mandi_code: str,
        days: int = 180,
    ) -> Dict[str, Any]:
        """Return chronological historical price series for a crop and mandi."""


class RoutingProvider(ABC):
    @abstractmethod
    def estimate_route(
        self,
        origin_lat: float,
        origin_lon: float,
        dest_lat: float,
        dest_lon: float,
        origin_label: str,
        dest_label: str,
    ) -> Dict[str, Any]:
        """Estimate road distance and travel duration between origin and destination."""


class StorageReferenceProvider(ABC):
    @abstractmethod
    def get_storage_reference(
        self,
        db: Session,
        crop_code: str,
        storage_type: str,
    ) -> Dict[str, Any]:
        """Return configurable post-harvest storage cost and deterioration parameters."""


class WeatherContextProvider(ABC):
    @abstractmethod
    def get_ambient_conditions(
        self,
        latitude: float,
        longitude: float,
        location_label: str,
    ) -> Dict[str, Any]:
        """Return current or seasonal ambient temperature/humidity context for storage risk."""

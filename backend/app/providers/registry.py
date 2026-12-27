"""Central Provider Registry enforcing strict LIVE vs DEMO data-mode consistency.

Guarantees that Mandi Price Intelligence Agent and Price Forecasting Agent ALWAYS
share an identifiable, non-mixed data lineage governed by central `DATA_MODE`.
"""
from __future__ import annotations

from typing import Dict, Optional

from app.config import get_settings
from app.providers.base import HistoricalPriceProvider, MandiPriceProvider
from app.providers.ceda_provider import CEDAProvider
from app.providers.datagovin_provider import DataGovInMandiProvider
from app.providers.demo_provider import DemoMandiPriceProvider


class ProviderRegistry:
    """Single source of truth for resolving active market & historical providers."""

    @staticmethod
    def resolve_mode(requested_mode: Optional[str] = None) -> str:
        raw = (requested_mode or get_settings().clean_data_mode or "demo").strip().lower()
        return "live" if raw == "live" else "demo"

    @classmethod
    def get_current_price_provider(cls, mode: Optional[str] = None) -> MandiPriceProvider:
        settings = get_settings()
        active_mode = cls.resolve_mode(mode)
        if active_mode == "live":
            if settings.datagovin_configured:
                return DataGovInMandiProvider(allow_demo_fallback=False)
            if settings.ceda_configured:
                return CEDAProvider()
            # No live credentials configured -> strictly return unconfigured live provider (never silently serve demo!)
            return DataGovInMandiProvider(allow_demo_fallback=False)
        return DemoMandiPriceProvider()

    @classmethod
    def get_historical_price_provider(cls, mode: Optional[str] = None) -> HistoricalPriceProvider:
        settings = get_settings()
        active_mode = cls.resolve_mode(mode)
        if active_mode == "live":
            # In LIVE mode, query DB rows strictly tagged data_mode='live' (ingested via data.gov.in / CEDA / CSV)
            if settings.ceda_configured:
                return CEDAProvider()
            return DataGovInMandiProvider(allow_demo_fallback=False)
        return DemoMandiPriceProvider()

    @classmethod
    def describe_lineage(cls, mode: Optional[str] = None) -> Dict[str, str]:
        settings = get_settings()
        active_mode = cls.resolve_mode(mode)
        if active_mode == "live":
            if settings.datagovin_configured:
                return {
                    "data_mode": "live",
                    "source_id": "datagovin_agmarknet",
                    "source_name": "data.gov.in (Agmarknet Official Daily Reports)",
                    "source_url": "https://www.data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi",
                }
            if settings.ceda_configured:
                return {
                    "data_mode": "live",
                    "source_id": "ceda_ashoka_agmarknet",
                    "source_name": "CEDA Agri Market Data (CEDA-AMD), Centre for Economic Data & Analysis, Ashoka University",
                    "source_url": "https://api.ceda.ashoka.edu.in/documentation/",
                }
            return {
                "data_mode": "live",
                "source_id": "live_unconfigured",
                "source_name": "Live provider credentials not configured",
                "source_url": "",
            }
        return {
            "data_mode": "demo",
            "source_id": "harvestiq_demo_prices",
            "source_name": "HARVESTIQ Simulated Reference Dataset (DEMO)",
            "source_url": "https://github.com/Just-Roshann/harvestiq",
        }

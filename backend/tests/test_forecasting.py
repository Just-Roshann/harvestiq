"""Tests for time-series forecasting service."""
import math
from datetime import date, timedelta

from app.schemas import HistoricalPointOut
from app.services.forecasting import generate_price_forecast


def _make_series(n: int = 120):
    start = date.today() - timedelta(days=n)
    pts = []
    for i in range(n):
        p = 2500.0 + i * 1.4 + 90.0 * math.sin(2.0 * math.pi * i / 95.0)
        pts.append(HistoricalPointOut(date=start + timedelta(days=i), min_price=p - 60, max_price=p + 60, modal_price=round(p, 2)))
    return pts


def test_forecast_normal_series():
    pts = _make_series(120)
    fc = generate_price_forecast(pts, horizon_days=30)
    assert len(fc["forecast_points"]) == 30
    assert fc["lower_bound"] <= fc["expected_price"] <= fc["upper_bound"]
    assert fc["data_sufficiency"] == "strong"
    assert fc["mae"] is not None
    assert fc["baseline_mae"] is not None


def test_forecast_limited_history_fallback():
    pts = _make_series(10)
    fc = generate_price_forecast(pts, horizon_days=14)
    assert fc["data_sufficiency"] == "limited"
    assert "EWMA" in fc["model_name"]
    assert len(fc["forecast_points"]) == 14

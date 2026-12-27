"""Time-series price forecasting service for HARVESTIQ.

Uses real statistical & machine-learning modeling (Ridge regression with damped
trend + Fourier seasonal terms) benchmarked against a Naive Last-Value baseline
using walk-forward out-of-sample evaluation (MAE, RMSE, MAPE).

Honestly reports data sufficiency, model limitations, and uncertainty bands.
"""
from __future__ import annotations

import math
from datetime import date, timedelta
from typing import List, Tuple

import numpy as np
from sklearn.linear_model import Ridge

from app.schemas import ForecastPointOut, HistoricalPointOut


def _build_features(indices: np.ndarray, period: float = 95.0) -> np.ndarray:
    """Build damped trend + multi-harmonic Fourier seasonal + short-lag features."""
    t = indices.astype(np.float64)
    return np.column_stack(
        [
            t,
            np.sqrt(np.maximum(t, 1.0)),
            np.sin(2.0 * np.pi * t / period),
            np.cos(2.0 * np.pi * t / period),
            np.sin(4.0 * np.pi * t / period),
            np.cos(4.0 * np.pi * t / period),
            np.sin(2.0 * np.pi * t / 30.0),
            np.cos(2.0 * np.pi * t / 30.0),
        ]
    )


def _fit_and_predict(
    prices: np.ndarray,
    future_steps: int,
    alpha: float = 12.0,
) -> Tuple[np.ndarray, float, bool]:
    """Fit Ridge harmonic trend model on price series and forecast forward."""
    n = len(prices)
    idx_train = np.arange(n)
    X_train = _build_features(idx_train)
    model = Ridge(alpha=alpha)
    model.fit(X_train, prices)

    idx_future = np.arange(n, n + future_steps)
    X_future = _build_features(idx_future)
    raw_pred = model.predict(X_future)

    # Anchor forecast smoothly to the latest observed modal price to prevent step-jump artifacts
    fitted_last = float(model.predict(X_train[-1:])[0])
    anchor_shift = float(prices[-1]) - fitted_last
    decay = np.exp(-np.arange(1, future_steps + 1) / 22.0)
    anchored = raw_pred + anchor_shift * decay

    # Detect whether seasonal harmonics contribute meaningfully (>1.5% peak-to-trough)
    seasonal_coefs = model.coef_[2:6]
    seasonal_strength = float(np.linalg.norm(seasonal_coefs))
    mean_p = max(float(np.mean(prices)), 1.0)
    seasonality_detected = (seasonal_strength / mean_p) > 0.015

    # Bound wild extrapolations to realistic commodity range relative to historical stats
    hist_min, hist_max = float(np.min(prices)), float(np.max(prices))
    low_cap = max(hist_min * 0.72, float(prices[-1]) * 0.60)
    high_cap = min(hist_max * 1.38, float(prices[-1]) * 1.45)
    anchored = np.clip(anchored, low_cap, high_cap)

    # Residual std on recent 45 points
    resid = prices - model.predict(X_train)
    resid_std = float(np.std(resid[-min(n, 45):]))
    return anchored, max(resid_std, float(prices[-1]) * 0.018), seasonality_detected


def generate_price_forecast(
    history: List[HistoricalPointOut],
    horizon_days: int = 30,
) -> dict:
    """Run forecast + walk-forward baseline comparison on chronological historical prices."""
    if not history:
        raise ValueError("No historical price data available for forecasting.")

    sorted_hist = sorted(history, key=lambda p: p.date)
    prices = np.array([float(p.modal_price) for p in sorted_hist], dtype=np.float64)
    n = len(prices)
    last_date: date = sorted_hist[-1].date
    current_price = float(prices[-1])

    limitations: List[str] = []

    if n < 21:
        # Insufficient history: fall back transparently to EWMA baseline
        alpha_ewma = 0.25
        level = float(prices[0])
        for p in prices[1:]:
            level = alpha_ewma * float(p) + (1 - alpha_ewma) * level
        vol = float(np.std(prices)) if n > 2 else current_price * 0.06
        fc_points = []
        for step in range(1, horizon_days + 1):
            spread = max(vol, current_price * 0.025) * math.sqrt(step / 7.0) * 1.4
            dt_str = (last_date + timedelta(days=step)).isoformat()
            fc_points.append(
                ForecastPointOut(
                    date=dt_str,
                    expected_price=round(level, 2),
                    lower_bound=round(max(level * 0.55, level - spread), 2),
                    upper_bound=round(level + spread, 2),
                )
            )
        return {
            "current_modal_price": round(current_price, 2),
            "expected_price": fc_points[-1].expected_price,
            "lower_bound": fc_points[-1].lower_bound,
            "upper_bound": fc_points[-1].upper_bound,
            "expected_change_pct": round(((fc_points[-1].expected_price - current_price) / current_price) * 100.0, 2),
            "model_name": "EWMA Baseline (Limited History)",
            "baseline_model_name": "Naive Last-Value",
            "mae": None,
            "rmse": None,
            "mape": None,
            "baseline_mae": None,
            "beats_baseline": False,
            "data_sufficiency": "limited",
            "confidence_note": "Fewer than 21 observations available; wide uncertainty bounds applied.",
            "limitations": [
                "Insufficient historical observations (<21 days) for seasonal modeling.",
                "Do not rely on this forecast alone for high-value storage commitments.",
            ],
            "trend_direction": "sideways",
            "seasonality_detected": False,
            "forecast_points": fc_points,
        }

    # Walk-forward validation on holdout window
    val_horizon = min(max(7, horizon_days // 2), max(7, n // 5), 21)
    train_prices = prices[:-val_horizon]
    actual_val = prices[-val_horizon:]

    model_name = "Ridge Harmonic-Trend (Seasonal + Damped)"
    pred_val, _, _ = _fit_and_predict(train_prices, val_horizon)
    naive_val = np.full(val_horizon, float(train_prices[-1]))

    mae = float(np.mean(np.abs(actual_val - pred_val)))
    rmse = float(np.sqrt(np.mean((actual_val - pred_val) ** 2)))
    mape = float(np.mean(np.abs((actual_val - pred_val) / np.maximum(actual_val, 1.0))) * 100.0)
    baseline_mae = float(np.mean(np.abs(actual_val - naive_val)))
    beats_baseline = mae <= baseline_mae

    # Full-series forecast
    preds, resid_std, seasonality_detected = _fit_and_predict(prices, horizon_days)

    # Blend conservatively toward naive if the model did not beat the baseline in holdout validation
    if not beats_baseline:
        preds = 0.55 * preds + 0.45 * current_price
        model_name = "Blended Ridge Harmonic + Naive Anchor"
        limitations.append(
            f"Backtest MAE (INR {mae:.1f}) exceeded naive baseline (INR {baseline_mae:.1f}); forecast was conservatively blended."
        )

    # Build uncertainty fan widening with sqrt(time)
    fc_points: List[ForecastPointOut] = []
    daily_returns = np.diff(prices[-60:]) / np.maximum(prices[-60:-1], 1.0)
    daily_vol = float(np.std(daily_returns)) if len(daily_returns) > 5 else 0.015
    for step in range(1, horizon_days + 1):
        exp_p = float(preds[step - 1])
        # Combine residual error and diffusive price volatility
        sigma = math.sqrt((resid_std ** 2) * (0.4 + step / 40.0) + (exp_p * daily_vol) ** 2 * step * 0.55)
        band = 1.645 * sigma  # ~90% nominal interval
        dt_str = (last_date + timedelta(days=step)).isoformat()
        fc_points.append(
            ForecastPointOut(
                date=dt_str,
                expected_price=round(exp_p, 2),
                lower_bound=round(max(exp_p * 0.52, exp_p - band), 2),
                upper_bound=round(min(exp_p * 1.58, exp_p + band), 2),
            )
        )

    end_exp = fc_points[-1].expected_price
    change_pct = ((end_exp - current_price) / current_price) * 100.0
    if change_pct > 1.5:
        trend = "upward"
    elif change_pct < -1.5:
        trend = "downward"
    else:
        trend = "sideways"

    data_suff = "strong" if n >= 120 else "adequate"
    limitations.append("Historical series does not capture sudden policy shocks (MSP changes, export bans) or extreme weather events.")
    limitations.append("Forecast intervals represent statistical uncertainty, not guaranteed future auction prices.")
    if horizon_days > 60:
        limitations.append("Forecast horizons beyond 60 days carry materially higher uncertainty.")

    return {
        "current_modal_price": round(current_price, 2),
        "expected_price": end_exp,
        "lower_bound": fc_points[-1].lower_bound,
        "upper_bound": fc_points[-1].upper_bound,
        "expected_change_pct": round(change_pct, 2),
        "model_name": model_name,
        "baseline_model_name": "Naive Last-Value Baseline",
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": round(mape, 2),
        "baseline_mae": round(baseline_mae, 2),
        "beats_baseline": beats_baseline,
        "data_sufficiency": data_suff,
        "confidence_note": (
            f"Walk-forward {val_horizon}-day holdout: model MAE INR {mae:.1f}/qtl "
            f"({'beats' if beats_baseline else 'blended with'} naive baseline INR {baseline_mae:.1f}/qtl; MAPE {mape:.1f}%)."
        ),
        "limitations": limitations,
        "trend_direction": trend,
        "seasonality_detected": seasonality_detected,
        "forecast_points": fc_points,
    }

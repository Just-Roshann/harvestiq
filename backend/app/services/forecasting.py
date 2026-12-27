"""Time-series price forecasting service v2.0 for HARVESTIQ.

- Strict chronological train/validation splits (ZERO random shuffling).
- Benchmarks Ridge Harmonic-Trend against BOTH Naive Last-Value and Seasonal Naive (7-day).
- Reports MAE, RMSE, MAPE, WAPE, training observations, validation period, and full lineage.
- Honestly flags insufficient history (<10 points) and baseline underperformance.
"""
from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Dict, List, Tuple

import numpy as np
from sklearn.linear_model import Ridge

from app.schemas import ForecastPointOut, HistoricalPointOut

MODEL_VERSION = "2.0.0"


def _build_features(indices: np.ndarray, period: float = 95.0) -> np.ndarray:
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
    n = len(prices)
    idx_train = np.arange(n)
    X_train = _build_features(idx_train)
    model = Ridge(alpha=alpha)
    model.fit(X_train, prices)

    idx_future = np.arange(n, n + future_steps)
    X_future = _build_features(idx_future)
    raw_pred = model.predict(X_future)

    fitted_last = float(model.predict(X_train[-1:])[0])
    anchor_shift = float(prices[-1]) - fitted_last
    decay = np.exp(-np.arange(1, future_steps + 1) / 22.0)
    anchored = raw_pred + anchor_shift * decay

    seasonal_coefs = model.coef_[2:6]
    seasonal_strength = float(np.linalg.norm(seasonal_coefs))
    mean_p = max(float(np.mean(prices)), 1.0)
    seasonality_detected = (seasonal_strength / mean_p) > 0.015

    hist_min, hist_max = float(np.min(prices)), float(np.max(prices))
    low_cap = max(hist_min * 0.72, float(prices[-1]) * 0.60)
    high_cap = min(hist_max * 1.38, float(prices[-1]) * 1.45)
    anchored = np.clip(anchored, low_cap, high_cap)

    resid = prices - model.predict(X_train)
    resid_std = float(np.std(resid[-min(n, 45):]))
    return anchored, max(resid_std, float(prices[-1]) * 0.018), seasonality_detected


def _inspect_series_quality(history: List[HistoricalPointOut]) -> Tuple[List[HistoricalPointOut], Dict[str, int]]:
    """Chronologically sort, deduplicate identical dates, detect gaps & statistical outliers (without deleting real spikes)."""
    sorted_raw = sorted(history, key=lambda p: p.date)
    deduped: List[HistoricalPointOut] = []
    seen_dates = set()
    dups = 0
    for pt in sorted_raw:
        if pt.date in seen_dates:
            dups += 1
            continue
        if pt.modal_price <= 0:
            continue
        seen_dates.add(pt.date)
        deduped.append(pt)

    missing_days = 0
    for i in range(1, len(deduped)):
        delta = (deduped[i].date - deduped[i - 1].date).days
        if delta > 1:
            missing_days += delta - 1

    outliers = 0
    if len(deduped) >= 10:
        arr = np.array([p.modal_price for p in deduped], dtype=np.float64)
        med = float(np.median(arr))
        mad = float(np.median(np.abs(arr - med))) or 1.0
        z = np.abs(arr - med) / (1.4826 * mad)
        outliers = int(np.sum(z > 3.5))

    return deduped, {
        "duplicate_dates_removed": dups,
        "missing_calendar_days": missing_days,
        "outlier_spikes_flagged": outliers,
    }


def _compute_wape(actual: np.ndarray, pred: np.ndarray) -> float:
    denom = float(np.sum(np.abs(actual)))
    if denom <= 0:
        return 0.0
    return float(np.sum(np.abs(actual - pred)) / denom * 100.0)


def generate_price_forecast(
    history: List[HistoricalPointOut],
    horizon_days: int = 30,
    source_id: str = "harvestiq_demo_prices",
    data_mode: str = "demo",
) -> dict:
    """Run chronological forecast with Naive + Seasonal Naive benchmarking and full lineage metadata."""
    cleaned, quality = _inspect_series_quality(history)
    if not cleaned:
        raise ValueError("No valid historical price observations available for forecasting.")

    prices = np.array([float(p.modal_price) for p in cleaned], dtype=np.float64)
    n = len(prices)
    start_date: date = cleaned[0].date
    last_date: date = cleaned[-1].date
    current_price = float(prices[-1])

    limitations: List[str] = []
    if quality["duplicate_dates_removed"] > 0:
        limitations.append(f"Removed {quality['duplicate_dates_removed']} duplicate date record(s) chronologically.")
    if quality["missing_calendar_days"] > 0:
        limitations.append(f"Detected {quality['missing_calendar_days']} missing calendar day(s) (non-trading/unreported days).")
    if quality["outlier_spikes_flagged"] > 0:
        limitations.append(f"Flagged {quality['outlier_spikes_flagged']} genuine price spike(s) (>3.5 MAD); retained to avoid masking market volatility.")

    base_lineage = {
        "model_version": MODEL_VERSION,
        "source_id": source_id,
        "data_mode": data_mode,
        "history_start_date": start_date.isoformat(),
        "history_end_date": last_date.isoformat(),
        "last_observation_date": last_date.isoformat(),
        "observation_count": n,
        "quality_checks": quality,
    }

    if n < 21:
        # Honest limited-history fallback (do NOT pretend seasonal ML works)
        alpha_ewma = 0.25
        level = float(prices[0])
        for p in prices[1:]:
            level = alpha_ewma * float(p) + (1 - alpha_ewma) * level
        vol = float(np.std(prices)) if n > 2 else current_price * 0.06
        fc_points = []
        for step in range(1, horizon_days + 1):
            spread = max(vol, current_price * 0.028) * math.sqrt(step / 7.0) * 1.5
            dt_str = (last_date + timedelta(days=step)).isoformat()
            fc_points.append(
                ForecastPointOut(
                    date=dt_str,
                    expected_price=round(level, 2),
                    lower_bound=round(max(level * 0.55, level - spread), 2),
                    upper_bound=round(level + spread, 2),
                )
            )
        limitations.extend([
            f"Insufficient historical observations ({n} < 21 minimum) for seasonal trend modeling.",
            "Wide uncertainty interval applied; do not rely on this estimate alone for storage commitments.",
        ])
        return {
            **base_lineage,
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
            "wape": None,
            "baseline_mae": None,
            "seasonal_naive_mae": None,
            "training_observations": n,
            "validation_period": "Not available (<21 observations)",
            "beats_baseline": False,
            "data_sufficiency": "limited",
            "confidence_note": f"Only {n} observations available; EWMA baseline with wide intervals used.",
            "limitations": limitations,
            "trend_direction": "sideways",
            "seasonality_detected": False,
            "forecast_points": fc_points,
        }

    # Strict chronological holdout validation (zero shuffling / zero future leakage)
    val_horizon = min(max(7, horizon_days // 2), max(7, n // 5), 21)
    train_prices = prices[:-val_horizon]
    actual_val = prices[-val_horizon:]
    val_start = cleaned[-val_horizon].date.isoformat()
    val_end = cleaned[-1].date.isoformat()

    model_name = "Ridge Harmonic-Trend (Seasonal + Damped)"
    pred_val, _, _ = _fit_and_predict(train_prices, val_horizon)
    naive_val = np.full(val_horizon, float(train_prices[-1]))
    # 7-day seasonal naive baseline
    if len(train_prices) >= 7:
        last_week = train_prices[-7:]
        seasonal_naive_val = np.array([last_week[i % 7] for i in range(val_horizon)], dtype=np.float64)
    else:
        seasonal_naive_val = naive_val

    mae = float(np.mean(np.abs(actual_val - pred_val)))
    rmse = float(np.sqrt(np.mean((actual_val - pred_val) ** 2)))
    safe_actual = np.maximum(actual_val, 1.0)
    mape = float(np.mean(np.abs((actual_val - pred_val) / safe_actual)) * 100.0)
    wape = _compute_wape(actual_val, pred_val)
    baseline_mae = float(np.mean(np.abs(actual_val - naive_val)))
    seasonal_naive_mae = float(np.mean(np.abs(actual_val - seasonal_naive_val)))
    best_baseline_mae = min(baseline_mae, seasonal_naive_mae)
    beats_baseline = mae <= best_baseline_mae

    preds, resid_std, seasonality_detected = _fit_and_predict(prices, horizon_days)
    if not beats_baseline:
        preds = 0.55 * preds + 0.45 * current_price
        model_name = "Blended Ridge Harmonic + Naive Anchor"
        limitations.append(
            f"Validation MAE (INR {mae:.1f}) did not beat best baseline (INR {best_baseline_mae:.1f}); forecast blended conservatively."
        )

    fc_points: List[ForecastPointOut] = []
    daily_returns = np.diff(prices[-60:]) / np.maximum(prices[-60:-1], 1.0)
    daily_vol = float(np.std(daily_returns)) if len(daily_returns) > 5 else 0.015
    for step in range(1, horizon_days + 1):
        exp_p = float(preds[step - 1])
        sigma = math.sqrt((resid_std ** 2) * (0.4 + step / 40.0) + (exp_p * daily_vol) ** 2 * step * 0.55)
        band = 1.645 * sigma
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
    trend = "upward" if change_pct > 1.5 else ("downward" if change_pct < -1.5 else "sideways")
    data_suff = "strong" if n >= 120 else "adequate"
    limitations.append("Historical series does not capture sudden policy shocks (MSP changes, export bans) or extreme weather events.")
    limitations.append("Prediction intervals express historical statistical uncertainty, not guaranteed future auction prices.")
    if horizon_days > 60:
        limitations.append("Forecast horizons beyond 60 days carry materially higher uncertainty.")

    return {
        **base_lineage,
        "current_modal_price": round(current_price, 2),
        "expected_price": end_exp,
        "lower_bound": fc_points[-1].lower_bound,
        "upper_bound": fc_points[-1].upper_bound,
        "expected_change_pct": round(change_pct, 2),
        "model_name": model_name,
        "baseline_model_name": "Naive Last-Value & 7d Seasonal Naive",
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": round(mape, 2),
        "wape": round(wape, 2),
        "baseline_mae": round(baseline_mae, 2),
        "seasonal_naive_mae": round(seasonal_naive_mae, 2),
        "training_observations": len(train_prices),
        "validation_period": f"{val_start} to {val_end} ({val_horizon}d chronological holdout)",
        "beats_baseline": beats_baseline,
        "data_sufficiency": data_suff,
        "confidence_note": (
            f"Chronological {val_horizon}d holdout ({val_start} → {val_end}): Ridge MAE INR {mae:.1f} vs "
            f"Naive INR {baseline_mae:.1f} / Seasonal Naive INR {seasonal_naive_mae:.1f} (WAPE {wape:.2f}%)."
        ),
        "limitations": limitations,
        "trend_direction": trend,
        "seasonality_detected": seasonality_detected,
        "forecast_points": fc_points,
    }

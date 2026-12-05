"""Transparent time-series forecasting for posting counts and skill mentions.

The methods are deliberately simple and backtested against a naive baseline.
Nothing here is a labour-market forecast: it extrapolates observed posting
counts, and the backtest error is reported alongside every prediction.

Methods
-------
- ``naive``: last observed value repeated.
- ``seasonal_naive``: value from the same month one year earlier.
- ``linear_seasonal``: log-linear trend plus multiplicative monthly factors,
  fitted on a trailing window.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

PERIOD = 12


@dataclass(frozen=True)
class ForecastResult:
    method: str
    forecast: np.ndarray
    lower: np.ndarray
    upper: np.ndarray
    backtest_mae: float
    backtest_mape: float
    backtest_smape: float
    backtest_mase: float
    backtest_bias: float
    naive_mae: float
    folds: int


def _as_array(values) -> np.ndarray:
    return np.asarray(values, dtype=float)


def seasonal_factors(y: np.ndarray, period: int = PERIOD) -> np.ndarray:
    """Multiplicative month factors from a ratio-to-moving-average decomposition.

    Factors are centred to mean 1 and clipped to a sane range so that a short
    or sparse series cannot produce extreme seasonality.
    """
    series = pd.Series(y)
    if len(series) < period * 2:
        return np.ones(period)
    moving = series.rolling(period, center=True).mean()
    ratio = (series / moving).replace([np.inf, -np.inf], np.nan).dropna()
    if ratio.empty:
        return np.ones(period)
    month = pd.Series(ratio.index % period, index=ratio.index)
    factors = ratio.groupby(month).mean().reindex(range(period)).ffill().bfill().fillna(1.0)
    factors = factors / factors.mean()
    return np.clip(factors.to_numpy(), 0.25, 4.0)


def _fit_linear_seasonal(y: np.ndarray, horizon: int, window: int = 36) -> np.ndarray:
    y = _as_array(y)
    train = y[-window:] if window and len(y) > window else y
    t = np.arange(len(train), dtype=float)
    logged = np.log1p(np.clip(train, 0, None))
    slope, intercept = np.polyfit(t, logged, 1)
    factors = seasonal_factors(y)
    steps = np.arange(1, horizon + 1)
    trend = intercept + slope * (len(train) - 1 + steps)
    months = (len(y) + steps - 1) % PERIOD
    forecast = np.expm1(trend) * factors[months]
    return np.clip(forecast, 0, None)


def _fit_seasonal_naive(y: np.ndarray, horizon: int) -> np.ndarray:
    y = _as_array(y)
    if len(y) < PERIOD:
        return np.repeat(y[-1] if len(y) else 0.0, horizon)
    last_year = y[-PERIOD:]
    return np.array([last_year[i % PERIOD] for i in range(horizon)], dtype=float)


def _fit_naive(y: np.ndarray, horizon: int) -> np.ndarray:
    y = _as_array(y)
    return np.repeat(y[-1] if len(y) else 0.0, horizon)


def _fit_ensemble(y: np.ndarray, horizon: int) -> np.ndarray:
    """Equal-weight average of seasonal naive and linear-seasonal forecasts."""
    return 0.5 * _fit_seasonal_naive(y, horizon) + 0.5 * _fit_linear_seasonal(y, horizon)


METHODS = {
    "naive": _fit_naive,
    "seasonal_naive": _fit_seasonal_naive,
    "linear_seasonal": _fit_linear_seasonal,
    "ensemble": _fit_ensemble,
}


def backtest(
    y: np.ndarray,
    method: str,
    horizon: int = PERIOD,
    folds: int = 3,
    min_train: int = 24,
    sliding_window: int | None = None,
) -> dict:
    """Rolling-origin backtest.

    The training set expands by default; ``sliding_window`` caps it to the most
    recent N months. Returns MAE, MAPE, sMAPE, MASE, bias and the error vector.

    MASE divides the MAE by the in-sample MAE of the naive one-step forecast
    (the mean absolute first difference of the training data). MASE < 1 means
    the method beats that naive benchmark.
    """
    y = _as_array(y)
    errors: list[np.ndarray] = []
    actuals: list[np.ndarray] = []
    mase_scales: list[float] = []
    for fold in range(folds):
        cutoff = len(y) - horizon * (fold + 1)
        if cutoff < min_train:
            break
        start = max(0, cutoff - sliding_window) if sliding_window else 0
        train = y[start:cutoff]
        prediction = METHODS[method](train, horizon)
        actual = y[cutoff:cutoff + horizon]
        errors.append(prediction - actual)
        actuals.append(actual)
        scale = float(np.mean(np.abs(np.diff(train)))) if len(train) > 1 else np.nan
        mase_scales.append(scale)
    if not errors:
        empty = np.array([])
        return {"mae": np.nan, "mape": np.nan, "smape": np.nan, "mase": np.nan,
                "bias": np.nan, "errors": empty}
    stacked = np.concatenate(errors)
    observed = np.concatenate(actuals)
    mask = observed > 0
    mape = float(np.mean(np.abs(stacked[mask]) / observed[mask])) if mask.any() else np.nan
    denominator = np.abs(observed) + np.abs(observed + stacked)
    smape_mask = denominator > 0
    smape = (
        float(np.mean(2 * np.abs(stacked[smape_mask]) / denominator[smape_mask]))
        if smape_mask.any() else np.nan
    )
    scale = float(np.nanmean(mase_scales)) if mase_scales else np.nan
    mase = float(np.mean(np.abs(stacked)) / scale) if scale and scale > 0 else np.nan
    return {
        "mae": float(np.mean(np.abs(stacked))),
        "mape": mape,
        "smape": smape,
        "mase": mase,
        "bias": float(np.mean(stacked)),
        "errors": stacked,
    }


def forecast_series(
    y,
    horizon: int = PERIOD,
    folds: int = 3,
    methods: tuple[str, ...] = ("naive", "seasonal_naive", "linear_seasonal", "ensemble"),
    sliding_window: int | None = None,
) -> ForecastResult:
    """Select the best backtested method and return a forecast with intervals.

    The naive MAE is the benchmark: a method is only chosen if it beats it.
    Intervals are approximate 95% bands from the backtest residual standard
    deviation, widened with the square root of the horizon.
    """
    y = _as_array(y)
    if len(y) < 18:
        raise ValueError("At least 18 monthly observations are required")

    scores = {
        method: backtest(y, method, horizon, folds, sliding_window=sliding_window)
        for method in methods
    }
    naive_mae = scores["naive"]["mae"]
    eligible = {
        method: score for method, score in scores.items()
        if not np.isnan(score["mae"])
    }
    if not eligible:
        raise ValueError("No method could be backtested")
    best = min(eligible, key=lambda method: eligible[method]["mae"])
    if best != "naive" and not np.isnan(naive_mae) and eligible[best]["mae"] >= naive_mae:
        best = "naive"

    forecast = METHODS[best](y, horizon)
    errors = scores[best]["errors"]
    residual_std = float(np.std(errors)) if len(errors) else float(np.std(y))
    steps = np.arange(1, horizon + 1)
    band = 1.96 * residual_std * np.sqrt(1 + steps / horizon)
    return ForecastResult(
        method=best,
        forecast=forecast,
        lower=np.clip(forecast - band, 0, None),
        upper=forecast + band,
        backtest_mae=scores[best]["mae"],
        backtest_mape=scores[best]["mape"],
        backtest_smape=scores[best]["smape"],
        backtest_mase=scores[best]["mase"],
        backtest_bias=scores[best]["bias"],
        naive_mae=naive_mae,
        folds=folds,
    )

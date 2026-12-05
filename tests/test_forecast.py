"""Unit tests for the forecasting module."""

from __future__ import annotations

import numpy as np
import pytest

from tech_jobs.forecast import backtest, forecast_series, seasonal_factors


def _series(months: int = 72) -> np.ndarray:
    t = np.arange(months)
    trend = 50 + 1.2 * t
    season = 1 + 0.25 * np.sin(2 * np.pi * t / 12)
    return np.clip(trend * season, 0, None)


def test_seasonal_factors_are_centred():
    factors = seasonal_factors(_series())
    assert len(factors) == 12
    assert factors.mean() == pytest.approx(1.0, abs=1e-6)
    assert (factors > 0).all()


def test_backtest_returns_finite_metrics():
    result = backtest(_series(), "linear_seasonal", horizon=12, folds=3)
    assert np.isfinite(result["mae"])
    assert np.isfinite(result["bias"])
    assert len(result["errors"]) == 36
    for metric in ("mape", "smape", "mase"):
        assert np.isfinite(result[metric])
    assert result["mase"] >= 0


def test_mase_is_zero_for_a_perfect_forecast():
    y = _series()
    # Reuse the seasonal naive prediction as "actual" so the forecast is exact.
    from tech_jobs.forecast import _fit_seasonal_naive

    perfect = _fit_seasonal_naive(y[:-12], 12)
    scores = backtest(np.concatenate([y[:-12], perfect]), "seasonal_naive", horizon=12, folds=1,
                      min_train=24)
    assert scores["mase"] == pytest.approx(0.0, abs=1e-9)
    assert scores["smape"] == pytest.approx(0.0, abs=1e-9)


def test_sliding_window_backtest_runs():
    expanding = backtest(_series(), "linear_seasonal", horizon=12, folds=3)
    sliding = backtest(_series(), "linear_seasonal", horizon=12, folds=3, sliding_window=24)
    assert np.isfinite(sliding["mae"])
    assert sliding["mae"] != expanding["mae"]


def test_linear_seasonal_beats_naive_on_trending_seasonal_data():
    scores = {
        method: backtest(_series(), method, horizon=12, folds=3)["mae"]
        for method in ("naive", "seasonal_naive", "linear_seasonal")
    }
    assert scores["linear_seasonal"] < scores["naive"]


def test_forecast_has_ordered_bounds_and_positive_values():
    result = forecast_series(_series(), horizon=12)
    assert len(result.forecast) == 12
    assert (result.lower >= 0).all()
    assert (result.lower <= result.forecast).all()
    assert (result.forecast <= result.upper).all()
    assert result.method in {"naive", "seasonal_naive", "linear_seasonal"}


def test_forecast_requires_enough_history():
    with pytest.raises(ValueError):
        forecast_series(np.arange(10, dtype=float))


def test_constant_series_forecasts_constant():
    result = forecast_series(np.repeat(42.0, 48), horizon=6)
    assert np.allclose(result.forecast, 42.0, atol=1.0)

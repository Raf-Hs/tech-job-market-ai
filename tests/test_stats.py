"""Unit tests for the statistical helpers."""

from __future__ import annotations

import numpy as np
import pytest

from tech_jobs.stats import bootstrap_ci, ols, pearson, rankdata, spearman


def test_pearson_perfect_and_inverse():
    x = np.arange(10, dtype=float)
    assert pearson(x, 2 * x + 1) == pytest.approx(1.0)
    assert pearson(x, -x) == pytest.approx(-1.0)


def test_pearson_handles_missing_and_constant():
    assert np.isnan(pearson([1, 2, 3], [1, 2]))
    assert np.isnan(pearson([1, 2, 3], [5, 5, 5]))
    x = np.array([1.0, 2.0, np.nan, 4.0, 5.0])
    y = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    assert pearson(x, y) == pytest.approx(1.0)


def test_rankdata_averages_ties():
    assert rankdata([10, 20, 20, 30]).tolist() == [1.0, 2.5, 2.5, 4.0]


def test_spearman_is_invariant_to_monotone_transform():
    x = np.arange(20, dtype=float)
    y = np.exp(x / 5)
    assert spearman(x, y) == pytest.approx(1.0)
    assert pearson(x, y) < 1.0


def test_bootstrap_ci_is_reproducible_and_contains_estimate():
    rng = np.random.default_rng(0)
    x = rng.normal(size=80)
    y = 0.5 * x + rng.normal(size=80)
    estimate = pearson(x, y)
    low, high = bootstrap_ci(x, y, n_boot=500)
    low2, high2 = bootstrap_ci(x, y, n_boot=500)
    assert (low, high) == (low2, high2)
    assert low <= estimate <= high
    assert low < high


def test_ols_recovers_known_coefficients():
    rng = np.random.default_rng(1)
    x1 = rng.normal(size=200)
    x2 = rng.normal(size=200)
    y = 3 + 2 * x1 - 1.5 * x2 + rng.normal(scale=0.1, size=200)
    result = ols(y, np.column_stack([x1, x2]), ["x1", "x2"])
    coef = result.by_term()
    assert result.n == 200
    assert result.r_squared > 0.99
    assert coef["intercept"].estimate == pytest.approx(3, abs=0.1)
    assert coef["x1"].estimate == pytest.approx(2, abs=0.05)
    assert coef["x2"].estimate == pytest.approx(-1.5, abs=0.05)
    for term in ("intercept", "x1", "x2"):
        assert coef[term].ci_low < coef[term].estimate < coef[term].ci_high


def test_ols_drops_non_finite_rows():
    x = np.array([1.0, 2.0, np.nan, 4.0, 5.0])
    y = np.array([2.0, 4.0, 6.0, 8.0, 10.0])
    result = ols(y, x, ["x"])
    assert result.n == 4
    assert result.by_term()["x"].estimate == pytest.approx(2.0)


def test_ols_requires_enough_rows():
    with pytest.raises(ValueError):
        ols([1, 2], [[1], [2]], ["x"])

"""Small, dependency-free statistical helpers for the exposure analysis.

Only numpy is used: correlations, a percentile bootstrap for confidence
intervals and ordinary least squares with heteroskedasticity-robust (HC1)
standard errors. These are descriptive tools; they do not identify causal
effects from observational data.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def _paired(x, y) -> tuple[np.ndarray, np.ndarray]:
    x = np.asarray(x, dtype=float).ravel()
    y = np.asarray(y, dtype=float).ravel()
    if x.shape != y.shape:
        # Unpaired inputs are a caller error; return no observations so the
        # statistic is NaN rather than silently truncating.
        empty = np.array([], dtype=float)
        return empty, empty
    mask = np.isfinite(x) & np.isfinite(y)
    return x[mask], y[mask]


def pearson(x, y) -> float:
    x, y = _paired(x, y)
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def rankdata(values) -> np.ndarray:
    """Average ranks, so ties share the mean of their positions."""
    values = np.asarray(values, dtype=float)
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(len(values), dtype=float)
    sorted_values = values[order]
    i = 0
    while i < len(values):
        j = i
        while j + 1 < len(values) and sorted_values[j + 1] == sorted_values[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return ranks


def spearman(x, y) -> float:
    x, y = _paired(x, y)
    if len(x) < 3:
        return float("nan")
    return pearson(rankdata(x), rankdata(y))


def bootstrap_ci(
    x,
    y,
    statistic=pearson,
    n_boot: int = 2000,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float]:
    """Percentile bootstrap interval for a paired statistic.

    Resamples observation pairs with replacement. A fixed seed makes the result
    reproducible.
    """
    x, y = _paired(x, y)
    if len(x) < 5:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    n = len(x)
    estimates = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        value = statistic(x[idx], y[idx])
        if np.isfinite(value):
            estimates.append(value)
    if not estimates:
        return (float("nan"), float("nan"))
    return (
        float(np.quantile(estimates, alpha / 2)),
        float(np.quantile(estimates, 1 - alpha / 2)),
    )


@dataclass(frozen=True)
class Coefficient:
    term: str
    estimate: float
    std_error: float
    ci_low: float
    ci_high: float


@dataclass(frozen=True)
class OlsResult:
    n: int
    r_squared: float
    adj_r_squared: float
    coefficients: tuple[Coefficient, ...]

    def by_term(self) -> dict[str, Coefficient]:
        return {c.term: c for c in self.coefficients}


def ols(y, X, names: list[str] | None = None) -> OlsResult:
    """OLS with an intercept and HC1 robust standard errors.

    Rows with any non-finite value are dropped. Confidence intervals use the
    normal approximation (1.96 standard errors), which is reasonable for the
    sample sizes here but is not an exact t distribution.
    """
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    if X.ndim == 1:
        X = X[:, None]
    mask = np.isfinite(y) & np.isfinite(X).all(axis=1)
    y, X = y[mask], X[mask]
    n, k = X.shape
    if n <= k + 1:
        raise ValueError("Not enough complete observations for the requested model")
    names = names or [f"x{i}" for i in range(k)]
    design = np.column_stack([np.ones(n), X])
    xtx_inv = np.linalg.pinv(design.T @ design)
    beta = xtx_inv @ design.T @ y
    residuals = y - design @ beta
    dof = n - design.shape[1]
    sigma2 = float(residuals @ residuals) / dof
    r_squared = 1 - float(residuals @ residuals) / float(((y - y.mean()) ** 2).sum())
    adj_r_squared = 1 - (1 - r_squared) * (n - 1) / dof

    # HC1 heteroskedasticity-robust covariance.
    meat = design.T @ (design * (residuals ** 2)[:, None])
    cov = xtx_inv @ meat @ xtx_inv * n / dof
    se = np.sqrt(np.clip(np.diag(cov), 0, None))

    coefficients = []
    for index, name in enumerate(["intercept", *names]):
        estimate = float(beta[index])
        error = float(se[index])
        coefficients.append(
            Coefficient(
                term=name,
                estimate=estimate,
                std_error=error,
                ci_low=estimate - 1.96 * error,
                ci_high=estimate + 1.96 * error,
            )
        )
    return OlsResult(
        n=n,
        r_squared=float(r_squared),
        adj_r_squared=float(adj_r_squared),
        coefficients=tuple(coefficients),
    )

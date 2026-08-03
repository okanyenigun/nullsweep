"""
Little's (1988) test for data Missing Completely At Random (MCAR).

The test compares, across the distinct missingness patterns in the data, the
observed-variable means against the maximum-likelihood means estimated under a
multivariate-normal MCAR model (fitted with the EM algorithm). Under the MCAR
null hypothesis the pattern-specific means coincide, and Little's statistic

    d^2 = sum_j n_j (xbar_j - mu_j)^T  Sigma_j^{-1}  (xbar_j - mu_j)

is asymptotically chi-squared with ``sum_j p_j - p`` degrees of freedom, where
``p_j`` is the number of observed variables in pattern ``j`` and ``p`` is the
number of variables.

Notes / assumptions:
- Operates on numeric columns only (the multivariate-normal model is undefined
  for categorical data). Non-numeric columns are ignored.
- Failing to reject MCAR is *not* proof of MCAR; it only means no MCAR-violating
  signal was found in the observed-variable means.
- Near-singular covariances are handled with the Moore-Penrose pseudo-inverse and
  a small ridge term for numerical stability.
"""

import numpy as np
import pandas as pd
from scipy import stats
from typing import Any, Dict
from ...config import DataType
from ...utils.decorators import to_pandas


def _em_mvn(data: np.ndarray, max_iter: int, tol: float, ridge: float):
    """
    Estimate the mean vector and covariance of a multivariate normal from data
    with missing entries (NaN) via the EM algorithm.
    """
    n, p = data.shape
    observed = ~np.isnan(data)

    mu = np.nanmean(data, axis=0)
    filled = np.where(observed, data, mu)
    sigma = np.atleast_2d(np.cov(filled, rowvar=False)) + ridge * np.eye(p)

    for _ in range(max_iter):
        t1 = np.zeros(p)
        t2 = np.zeros((p, p))

        for i in range(n):
            row = data[i]
            obs = observed[i]
            mis = ~obs

            if not mis.any():
                t1 += row
                t2 += np.outer(row, row)
                continue

            oi = np.where(obs)[0]
            mi = np.where(mis)[0]

            sigma_oo_inv = np.linalg.pinv(sigma[np.ix_(oi, oi)])
            beta = sigma[np.ix_(mi, oi)] @ sigma_oo_inv

            filled_row = row.copy()
            filled_row[mi] = mu[mi] + beta @ (row[oi] - mu[oi])

            t1 += filled_row

            cond_cov = sigma[np.ix_(mi, mi)] - beta @ sigma[np.ix_(oi, mi)]
            correction = np.zeros((p, p))
            correction[np.ix_(mi, mi)] = cond_cov
            t2 += np.outer(filled_row, filled_row) + correction

        mu_new = t1 / n
        sigma_new = t2 / n - np.outer(mu_new, mu_new) + ridge * np.eye(p)

        delta = max(
            float(np.max(np.abs(mu_new - mu))),
            float(np.max(np.abs(sigma_new - sigma))),
        )
        mu, sigma = mu_new, sigma_new
        if delta < tol:
            break

    return mu, sigma


@to_pandas
def little_mcar_test(
    df: DataType,
    alpha: float = 0.05,
    max_iter: int = 100,
    tol: float = 1e-6,
    ridge: float = 1e-6,
) -> Dict[str, Any]:
    """
    Run Little's MCAR test on the numeric columns of ``df``.

    Args:
        df (DataType): A pandas or Polars DataFrame.
        alpha (float): Significance level for rejecting the MCAR null.
        max_iter (int): Maximum EM iterations.
        tol (float): EM convergence tolerance.
        ridge (float): Ridge added to covariance diagonals for stability.

    Returns:
        Dict[str, Any]: Test results with keys ``label`` (``MCAR_consistent`` /
        ``not_MCAR`` / ``undetermined``), ``statistic``, ``df``, ``p_value``,
        ``reject_mcar``, ``n_patterns``, ``n_variables``, ``alpha``,
        ``applicable``, and ``message``.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError(
            f"Expected a pandas or Polars DataFrame, got {type(df).__name__}."
        )
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        raise TypeError("'alpha' must be a numeric value.")
    if not (0 < alpha < 1):
        raise ValueError("'alpha' must be in the range (0, 1).")
    if isinstance(max_iter, bool) or not isinstance(max_iter, int):
        raise TypeError("'max_iter' must be a positive integer.")
    if max_iter <= 0:
        raise ValueError("'max_iter' must be a positive integer.")
    if isinstance(tol, bool) or not isinstance(tol, (int, float)):
        raise TypeError("'tol' must be a positive numeric value.")
    if tol <= 0:
        raise ValueError("'tol' must be a positive numeric value.")
    if isinstance(ridge, bool) or not isinstance(ridge, (int, float)):
        raise TypeError("'ridge' must be a non-negative numeric value.")
    if ridge < 0:
        raise ValueError("'ridge' must be non-negative.")
    numeric = df.select_dtypes(include=[np.number])
    numeric = numeric.dropna(axis=1, how="all")
    keep = [c for c in numeric.columns if numeric[c].dropna().nunique() > 1]
    numeric = numeric[keep]
    p = numeric.shape[1]

    result: Dict[str, Any] = {
        "label": "undetermined",
        "statistic": None,
        "df": None,
        "p_value": None,
        "reject_mcar": None,
        "n_patterns": None,
        "n_variables": p,
        "alpha": alpha,
        "applicable": False,
        "message": None,
    }

    if p < 2:
        result["message"] = (
            "Little's MCAR test requires at least two numeric columns with variance."
        )
        return result

    data = numeric.to_numpy(dtype=float)
    data = data[~np.all(np.isnan(data), axis=1)]
    n = data.shape[0]

    if np.isnan(data).sum() == 0:
        result["message"] = (
            "No missing values in numeric columns; MCAR test is not applicable."
        )
        return result

    if n < p + 1:
        result["message"] = (
            "Not enough rows to estimate the multivariate-normal parameters."
        )
        return result

    mu, sigma = _em_mvn(data, max_iter=max_iter, tol=tol, ridge=ridge)

    observed = ~np.isnan(data)
    patterns: Dict[tuple, list] = {}
    for i in range(n):
        patterns.setdefault(tuple(observed[i].tolist()), []).append(i)

    d2 = 0.0
    dof = 0
    for key, idx in patterns.items():
        oi = np.where(np.array(key))[0]
        if oi.size == 0:
            continue
        xbar = np.mean(data[np.ix_(idx, oi)], axis=0)
        diff = xbar - mu[oi]
        sigma_obs_inv = np.linalg.pinv(sigma[np.ix_(oi, oi)])
        d2 += len(idx) * float(diff @ sigma_obs_inv @ diff)
        dof += oi.size
    dof -= p

    if dof <= 0:
        result["message"] = (
            "Non-positive degrees of freedom (too few distinct missingness patterns)."
        )
        return result

    p_value = float(stats.chi2.sf(d2, dof))
    reject = bool(p_value < alpha)

    result.update(
        {
            "label": "NOT_MCAR" if reject else "MCAR_consistent",
            "statistic": float(d2),
            "df": int(dof),
            "p_value": p_value,
            "reject_mcar": reject,
            "n_patterns": len([k for k in patterns if any(k)]),
            "applicable": True,
            "message": (
                "MCAR rejected: missingness depends on observed data."
                if reject
                else "Failed to reject MCAR (consistent with MCAR)."
            ),
        }
    )
    return result

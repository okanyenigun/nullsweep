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
from typing import Any, Dict
from ...config import DataType, get_dataframe_engine
from ...utils.optional import import_optional_module


MCAR_CONSISTENT = "MCAR_consistent"
NOT_MCAR = "not_MCAR"
UNDETERMINED = "undetermined"


def _numeric_pandas(df: DataType):
    """Return the numeric columns of df as a pandas DataFrame (Polars converted)."""
    engine = get_dataframe_engine(df)
    if engine == "polars":
        df = df.to_pandas()
    return df.select_dtypes(include=[np.number])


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
    stats = import_optional_module("scipy.stats", "stats", "MCAR testing (Little's test)")

    numeric = _numeric_pandas(df)
    numeric = numeric.dropna(axis=1, how="all")
    keep = [c for c in numeric.columns if numeric[c].dropna().nunique() > 1]
    numeric = numeric[keep]
    p = numeric.shape[1]

    result: Dict[str, Any] = {
        "label": UNDETERMINED,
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
        result["message"] = "No missing values in numeric columns; MCAR test is not applicable."
        return result

    if n < p + 1:
        result["message"] = "Not enough rows to estimate the multivariate-normal parameters."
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
            "label": NOT_MCAR if reject else MCAR_CONSISTENT,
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

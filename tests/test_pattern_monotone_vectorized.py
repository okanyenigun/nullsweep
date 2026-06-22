import numpy as np
import pandas as pd
import pytest

from nullsweep.patterns.monotone.pandas_engine import PandasDFPatternDetector


def _brute_force_implication(df):
    """Reference O(k^2) implication matrix: i missing => j missing."""
    df_na = df.isna()
    cols = [c for c in df_na.columns if df_na[c].any()]
    mat = pd.DataFrame(False, index=cols, columns=cols)
    for a in cols:
        for b in cols:
            if a == b:
                continue
            mat.loc[a, b] = bool((df_na[b] | ~df_na[a]).all())
    return cols, mat


def _brute_force_monotone(df):
    cols, mat = _brute_force_implication(df)
    if len(cols) < 2:
        return False
    counts = df.isna()[cols].sum()
    order = sorted(cols, key=lambda c: (counts[c], cols.index(c)))
    return all(bool(mat.loc[order[i], order[i + 1]]) for i in range(len(order) - 1))


@pytest.mark.parametrize("seed", range(10))
def test_vectorized_matches_brute_force_random_wide(seed):
    rng = np.random.RandomState(seed)
    n_rows, n_cols = 40, 12
    data = rng.normal(size=(n_rows, n_cols))
    df = pd.DataFrame(data, columns=[f"c{i}" for i in range(n_cols)])
    # Inject varied missingness, some nested, some not.
    for j in range(n_cols):
        frac = rng.uniform(0, 0.6)
        df.iloc[rng.rand(n_rows) < frac, j] = np.nan

    detector = PandasDFPatternDetector(df)
    monotone, matrix = detector.detect_monotone()

    exp_cols, exp_matrix = _brute_force_implication(df)
    if not exp_cols:
        assert matrix.empty
        return

    # Same labels and same boolean content as the reference implementation.
    assert list(matrix.index) == exp_cols
    assert list(matrix.columns) == exp_cols
    pd.testing.assert_frame_equal(matrix, exp_matrix)
    assert monotone == _brute_force_monotone(df)


def test_vectorized_detects_constructed_monotone_chain():
    # c0 ⊆ c1 ⊆ c2 nested missingness (a clean monotone chain).
    df = pd.DataFrame({
        "c0": [1, 2, 3, 4, 5],
        "c1": [1, 2, 3, 4, None],
        "c2": [1, 2, 3, None, None],
        "c3": [1, 2, None, None, None],
    })
    detector = PandasDFPatternDetector(df)
    monotone, matrix = detector.detect_monotone()

    assert monotone is True
    # implication: fewer-missing column ⇒ more-missing column
    assert bool(matrix.loc["c1", "c2"]) is True
    assert bool(matrix.loc["c2", "c1"]) is False


def test_pandas_polars_monotone_parity():
    pl = pytest.importorskip("polars")
    from nullsweep.patterns.monotone.polars_engine import PolarsDFPatternDetector

    df = pd.DataFrame({
        "a": [1, None, None, None],
        "b": [1, 2, None, None],
        "c": [1, 2, 3, None],
        "d": [1, 2, 3, 4],
    })

    pandas_flag, _ = PandasDFPatternDetector(df).detect_monotone()
    polars_flag, polars_matrix = PolarsDFPatternDetector(pl.DataFrame(df)).detect_monotone()

    assert pandas_flag == polars_flag is True
    # Polars matrix columns are the missing-bearing columns.
    assert polars_matrix.columns == ["a", "b", "c"]

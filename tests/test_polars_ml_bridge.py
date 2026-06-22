import numpy as np
import pandas as pd
import pytest

pytest.importorskip("polars")
pytest.importorskip("sklearn")

import polars as pl
import nullsweep as ns
from nullsweep.utils.decorators import to_pandas, series_to_pandas


def _pandas_frame():
    rng = np.random.RandomState(0)
    df = pd.DataFrame({
        "A": rng.normal(size=30),
        "B": rng.normal(size=30),
        "C": rng.normal(size=30),
    })
    df.loc[[3, 7, 15], "A"] = np.nan
    df.loc[[5, 20], "B"] = np.nan
    return df


# --- the @to_pandas / @series_to_pandas bridge itself --------------------------

def test_to_pandas_round_trips_polars_dataframe():
    @to_pandas
    def passthrough(df):
        assert isinstance(df, pd.DataFrame)  # converted on the way in
        return df

    pldf = pl.DataFrame({"x": [1.0, 2.0, 3.0], "y": ["a", "b", "c"]})
    out = passthrough(pldf)

    assert isinstance(out, pl.DataFrame)            # converted back on the way out
    assert out.to_pandas().equals(pldf.to_pandas())  # values preserved


def test_to_pandas_leaves_pandas_untouched():
    @to_pandas
    def passthrough(df):
        return df

    pdf = pd.DataFrame({"x": [1.0, 2.0], "y": [3.0, 4.0]})
    out = passthrough(pdf)

    assert isinstance(out, pd.DataFrame)
    pd.testing.assert_frame_equal(out, pdf)


def test_series_to_pandas_round_trips_polars_series():
    @series_to_pandas
    def passthrough(s):
        assert isinstance(s, pd.Series)
        return s

    s = pl.Series("v", [1.0, 2.0, 3.0])
    out = passthrough(s)

    assert isinstance(out, pl.Series)
    assert out.to_list() == s.to_list()


# --- the bridge on the ML imputers (knn / mice / regression) -------------------

@pytest.mark.parametrize(
    "strategy, kwargs",
    [
        ("knn", {"n_neighbors": 3}),
        ("mice", {"random_state": 0}),
        ("regression", {}),
    ],
)
def test_polars_ml_imputer_matches_pandas(strategy, kwargs):
    pdf = _pandas_frame()
    pldf = pl.from_pandas(pdf)

    pandas_result = ns.impute_nulls(pdf, column="A", strategy=strategy, **kwargs)
    polars_result = ns.impute_nulls(pldf, column="A", strategy=strategy, **kwargs)

    # Round-trip: Polars in -> Polars out, same shape and column order.
    assert isinstance(polars_result, pl.DataFrame)
    assert polars_result.columns == list(pandas_result.columns)
    assert polars_result.height == len(pandas_result)

    # Target imputed; untargeted column preserved (only the target is written back).
    assert polars_result["A"].null_count() == 0
    assert polars_result["B"].null_count() == pldf["B"].null_count() == 2

    # Property: the bridge is transparent — identical to the pure-pandas path.
    np.testing.assert_allclose(
        polars_result.to_pandas()["A"].to_numpy(),
        pandas_result["A"].to_numpy(),
        rtol=1e-9,
        atol=1e-9,
    )


def test_polars_ml_imputer_does_not_mutate_input():
    pldf = pl.from_pandas(_pandas_frame())
    before = pldf["A"].null_count()

    ns.impute_nulls(pldf, column="A", strategy="knn", n_neighbors=3)

    # Polars frames are immutable; the original must be untouched.
    assert pldf["A"].null_count() == before == 3

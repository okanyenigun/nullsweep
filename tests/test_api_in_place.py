import pytest
import pandas as pd
import nullsweep as ns


def _base_df():
    return pd.DataFrame(
        {
            "A": [1.0, 2.0, None, 4.0],
            "B": [10.0, None, 30.0, 40.0],
            "C": [100.0, 200.0, 300.0, 400.0],
        }
    )


# --- in_place=True mutates the caller's object, for every strategy family ----

def test_in_place_single_imputer_mutates_original():
    df = _base_df()
    returned = ns.impute_nulls(df, column="A", strategy="mean", in_place=True)

    assert returned is df
    assert df["A"].isna().sum() == 0


def test_in_place_knn_mutates_original():
    df = _base_df()
    returned = ns.impute_nulls(df, column="A", strategy="knn", in_place=True)

    assert returned is df
    assert df["A"].isna().sum() == 0
    # untargeted column keeps its original missing value (only target written back)
    assert df["B"].isna().sum() == 1


def test_in_place_mice_mutates_original():
    df = _base_df()
    returned = ns.impute_nulls(df, column="A", strategy="mice", in_place=True)

    assert returned is df
    assert df["A"].isna().sum() == 0


def test_in_place_regression_mutates_original():
    df = _base_df()
    returned = ns.impute_nulls(df, column="A", strategy="regression", in_place=True)

    assert returned is df
    assert df["A"].isna().sum() == 0


def test_in_place_flag_adds_columns_to_original():
    df = _base_df()
    returned = ns.impute_nulls(df, column=["A", "B"], strategy="flag", in_place=True)

    assert returned is df
    assert "A_missing" in df.columns
    assert "B_missing" in df.columns
    assert df["A_missing"].tolist() == [0, 0, 1, 0]


def test_in_place_listwise_drops_rows_from_original():
    df = _base_df()
    returned = ns.impute_nulls(df, strategy="listwise", threshold=1, in_place=True)

    assert returned is df
    # rows with any missing (index 1 and 2) are removed
    assert df.index.tolist() == [0, 3]
    assert df.isna().sum().sum() == 0


def test_in_place_delete_column_drops_columns_from_original():
    df = _base_df()
    returned = ns.impute_nulls(df, strategy="delete_column", in_place=True)

    assert returned is df
    # columns A and B had missing values and are removed
    assert list(df.columns) == ["C"]


# --- in_place=False never touches the caller's object --------------------------

@pytest.mark.parametrize(
    "strategy, column, extra",
    [
        ("mean", "A", {}),
        ("knn", "A", {}),
        ("flag", ["A"], {}),
        ("listwise", None, {"threshold": 1}),
        ("delete_column", None, {}),
    ],
)
def test_not_in_place_leaves_original_untouched(strategy, column, extra):
    df = _base_df()
    snapshot = df.copy()

    returned = ns.impute_nulls(df, column=column, strategy=strategy, in_place=False, **extra)

    assert returned is not df
    pd.testing.assert_frame_equal(df, snapshot)


# --- Polars cannot be mutated in place: warn and return a new frame ------------

def test_in_place_polars_warns_and_returns_new_frame():
    pl = pytest.importorskip("polars")
    df = pl.DataFrame({"A": [1.0, 2.0, None, 4.0], "B": [10.0, 20.0, 30.0, 40.0]})

    with pytest.warns(UserWarning, match="not supported for Polars"):
        result = ns.impute_nulls(df, column="A", strategy="mean", in_place=True)

    assert result["A"].null_count() == 0
    # original Polars frame is unchanged (immutable)
    assert df["A"].null_count() == 1

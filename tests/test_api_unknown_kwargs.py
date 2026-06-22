import warnings
import pytest
import pandas as pd
import nullsweep as ns


def _df():
    return pd.DataFrame(
        {
            "A": [1.0, 2.0, None, 4.0],
            "B": [10.0, None, 30.0, 40.0],
            "C": [100.0, 200.0, 300.0, 400.0],
        }
    )


# --- typos / unknown kwargs surface as warnings -------------------------------

def test_typo_kwarg_warns_and_uses_default():
    df = _df()
    with pytest.warns(UserWarning, match="n_neighbours"):
        result = ns.impute_nulls(df, column="A", strategy="knn", n_neighbours=1)

    # typo was dropped, so the default n_neighbors=5 path still imputes the column
    assert result["A"].isna().sum() == 0


def test_warning_lists_accepted_parameters():
    df = _df()
    with pytest.warns(UserWarning, match="n_neighbors"):
        # message should advertise the real parameter name to help fix the typo
        ns.impute_nulls(df, column="A", strategy="knn", nieghbors=3)


def test_fill_value_dropped_for_handler_that_ignores_it_warns():
    df = _df()
    with pytest.warns(UserWarning, match="fill_value"):
        ns.impute_nulls(df, column="A", strategy="knn", fill_value=0)


def test_strategy_params_dropped_warns():
    df = _df()
    with pytest.warns(UserWarning, match="strategy_params"):
        # KNN does not accept strategy_params
        ns.impute_nulls(df, column="A", strategy="knn", strategy_params={"x": 1})


# --- valid kwargs do NOT warn -------------------------------------------------

def test_valid_kwarg_does_not_warn():
    df = _df()
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # any warning becomes an error
        result = ns.impute_nulls(df, column="A", strategy="knn", n_neighbors=1)
    assert result["A"].isna().sum() == 0


def test_valid_strategy_params_does_not_warn():
    df = pd.DataFrame({"feature": [1.0, None, 3.0, 4.0, 5.0, 6.0]})
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = ns.impute_nulls(
            df,
            column="feature",
            strategy="auto",
            strategy_params={"allow_ordered_interpolation": True},
        )
    assert result["feature"].isna().sum() == 0


def test_fill_value_accepted_by_constant_does_not_warn():
    df = _df()
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = ns.impute_nulls(df, column="A", strategy="constant", fill_value=0)
    assert result.loc[2, "A"] == 0


def test_deletion_threshold_kwarg_does_not_warn():
    # 'A' is 50% missing so threshold=0.5 has a column to delete
    df = pd.DataFrame({"A": [1.0, None, None, 4.0], "B": [1.0, 2.0, 3.0, 4.0]})
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        result = ns.impute_nulls(df, strategy="delete_column", threshold=0.5)
    assert list(result.columns) == ["B"]


# --- deprecated args warn as DeprecationWarning, not unknown-kwarg -------------

def test_deprecated_feature_arg_warns_deprecation_only():
    df = _df()
    with pytest.warns(DeprecationWarning, match="'feature' argument is deprecated"):
        result = ns.impute_nulls(df, strategy="mean", feature="A")
    assert result["A"].isna().sum() == 0

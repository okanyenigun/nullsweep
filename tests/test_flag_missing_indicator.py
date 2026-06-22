import pandas as pd
import pytest

from nullsweep.api import impute_nulls
from nullsweep.flag.pandas_engine.indicator import MissingIndicatorPandas


def test_missing_indicator_defaults_to_columns_with_missing_values():
    df = pd.DataFrame(
        {
            "has_missing": [1.0, None],
            "complete": [2.0, 3.0],
        }
    )

    result = MissingIndicatorPandas().fit_transform(df)

    assert "has_missing_missing" in result.columns
    assert "complete_missing" not in result.columns
    assert result["has_missing_missing"].tolist() == [0, 1]


def test_missing_indicator_can_include_all_columns_explicitly():
    df = pd.DataFrame(
        {
            "has_missing": [1.0, None],
            "complete": [2.0, 3.0],
        }
    )

    result = MissingIndicatorPandas(include_all_columns=True).fit_transform(df)

    assert result["has_missing_missing"].tolist() == [0, 1]
    assert result["complete_missing"].tolist() == [0, 0]


def test_missing_indicator_explicit_complete_column_still_gets_indicator():
    df = pd.DataFrame({"complete": [2.0, 3.0]})

    result = MissingIndicatorPandas(column="complete").fit_transform(df)

    assert result["complete_missing"].tolist() == [0, 0]


def test_missing_indicator_rejects_generated_name_collision():
    df = pd.DataFrame(
        {
            "feature": [1.0, None],
            "feature_missing": ["keep", "me"],
        }
    )

    with pytest.raises(ValueError, match="already exist"):
        MissingIndicatorPandas(column="feature").fit(df)


def test_missing_indicator_does_not_mutate_input_dataframe():
    df = pd.DataFrame({"feature": [1.0, None]})

    result = MissingIndicatorPandas().fit_transform(df)

    assert "feature_missing" not in df.columns
    assert "feature_missing" in result.columns


def test_missing_indicator_public_api_accepts_all_column_opt_in():
    df = pd.DataFrame(
        {
            "has_missing": [1.0, None],
            "complete": [2.0, 3.0],
        }
    )

    result = impute_nulls(df, strategy="flag", include_all_columns=True)

    assert "has_missing_missing" in result.columns
    assert "complete_missing" in result.columns


def test_polars_missing_indicator_rejects_generated_name_collision():
    pl = pytest.importorskip("polars")
    from nullsweep.flag.polars_engine.indicator import MissingIndicatorPolars

    df = pl.DataFrame(
        {
            "feature": [1.0, None],
            "feature_missing": ["keep", "me"],
        }
    )

    with pytest.raises(ValueError, match="already exist"):
        MissingIndicatorPolars(column="feature").fit(df)

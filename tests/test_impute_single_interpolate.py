import pytest
import pandas as pd

from nullsweep.impute.single.pandas_engine.interpolate import LinearInterpolationImputerPandas


def test_linear_interpolation_imputer_initialization():
    imputer = LinearInterpolationImputerPandas(column="feature", method="linear")
    assert imputer.column == "feature"
    assert imputer.method == "linear"
    assert imputer.is_fitted is False

def test_linear_interpolation_imputer_fit():
    imputer = LinearInterpolationImputerPandas(column="feature")
    df = pd.DataFrame({"feature": [1, 2, None, 4]})

    result = imputer.fit(df)
    assert result is imputer  # Ensure fit returns self
    assert imputer.is_fitted is True  # Ensure is_fitted is set to True


def test_linear_interpolation_imputer_fit_empty_dataframe():
    imputer = LinearInterpolationImputerPandas(column="feature")
    df = pd.DataFrame({"feature": []})

    with pytest.raises(ValueError, match="Cannot fit an imputer on an empty DataFrame"):
        imputer.fit(df)

def test_linear_interpolation_imputer_transform_not_fitted():
    imputer = LinearInterpolationImputerPandas(column="feature")
    df = pd.DataFrame({"feature": [1, None, 2]})

    with pytest.raises(RuntimeError, match="This LinearInterpolationImputer instance is not fitted yet."):
        imputer.transform(df)


def test_linear_interpolation_imputer_transform():
    imputer = LinearInterpolationImputerPandas(column="feature", method="linear")
    df = pd.DataFrame({"feature": [1, None, 3, None, 5]})

    imputer.fit(df)
    transformed = imputer.transform(df.copy())
    expected = pd.DataFrame({"feature": [1, 2, 3, 4, 5]}, dtype=float)
    
    pd.testing.assert_frame_equal(transformed, expected)

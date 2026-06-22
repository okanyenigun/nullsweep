import pytest
import pandas as pd
from nullsweep.impute.single.pandas_engine.direction import DirectionFillImputer

def test_direction_fill_imputer_initialization():
    # Test valid initialization
    imputer = DirectionFillImputer(column="feature", strategy='forwardfill')
    assert imputer.column == "feature"
    assert imputer.strategy == 'forwardfill'
    assert imputer.is_fitted is False

    imputer = DirectionFillImputer(column="feature", strategy='backfill')
    assert imputer.strategy == 'backfill'
    assert imputer.is_fitted is False

    # Test invalid strategy
    with pytest.raises(ValueError, match="Strategy must be either 'forwardfill' or 'backfill'."):
        DirectionFillImputer(column="feature", strategy='invalid_strategy')

def test_direction_fill_imputer_fit():
    imputer = DirectionFillImputer(column="feature", strategy='forwardfill')
    df = pd.DataFrame({"feature": [1, 2, None, 4]})

    result = imputer.fit(df)
    assert result is imputer  # Ensure fit returns self
    assert imputer.is_fitted is True  # Ensure is_fitted is set to True


def test_direction_fill_imputer_transform_forwardfill():
    imputer = DirectionFillImputer(column="feature", strategy='forwardfill')
    df = pd.DataFrame({"feature": [1, None, 2, None, 3]})

    imputer.fit(df)
    transformed = imputer.transform(df.copy())
    expected = pd.DataFrame({"feature": [1, 1, 2, 2, 3]}, dtype=float)  # Explicitly set dtype to float
    
    pd.testing.assert_frame_equal(transformed, expected)

def test_direction_fill_imputer_transform_backfill():
    imputer = DirectionFillImputer(column="feature", strategy='backfill')
    df = pd.DataFrame({"feature": [1, None, 2, None, 3]})

    imputer.fit(df)
    transformed = imputer.transform(df.copy())
    expected = pd.DataFrame({"feature": [1, 2, 2, 3, 3]}, dtype=float)  # Match dtype
    
    pd.testing.assert_frame_equal(transformed, expected)

def test_direction_fill_imputer_transform_not_fitted():
    imputer = DirectionFillImputer(column="feature", strategy='forwardfill')
    df = pd.DataFrame({"feature": [1, None, 2]})

    with pytest.raises(RuntimeError, match="This FillImputer instance is not fitted yet."):
        imputer.transform(df)


def test_direction_fill_imputer_transform_dataframe_from_object_values():
    imputer = DirectionFillImputer(column="feature", strategy='forwardfill')
    df = pd.DataFrame({"feature": [1, None, 2, None, 3]}, dtype=object)

    imputer.fit(df)
    transformed = imputer.transform(df.copy())
    expected = pd.DataFrame({"feature": [1, 1, 2, 2, 3]})
    
    pd.testing.assert_frame_equal(transformed, expected)


def test_direction_fill_imputer_fit_transform():
    imputer = DirectionFillImputer(column="feature", strategy='forwardfill')
    df = pd.DataFrame({"feature": [1, None, 2, None, 3]})

    transformed = imputer.fit_transform(df.copy())
    expected = pd.DataFrame({"feature": [1, 1, 2, 2, 3]}, dtype=float)  # Match dtype
    
    pd.testing.assert_frame_equal(transformed, expected)

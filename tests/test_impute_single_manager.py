import pytest
import pandas as pd
from nullsweep.impute.single.pandas_engine.manager import SingleImputationPandas
from nullsweep.impute.single.pandas_engine.categorical import SingleCategoricalImputer
from nullsweep.impute.single.pandas_engine.continuous import SimpleImputerWrapper
from nullsweep.impute.single.pandas_engine.interpolate import LinearInterpolationImputerPandas
from nullsweep.impute.single.pandas_engine.direction import DirectionFillImputer


def test_impute_single_feature_continuous_mean():
    df = pd.DataFrame({'feature': [1, 2, None, 4, 5]})
    manager = SingleImputationPandas("mean", column="feature")
    result_df = manager.fit_transform(df.copy())
    expected_df = pd.DataFrame({'feature': [1, 2, 3, 4, 5]}, dtype=float)  # Match dtype to float64
    
    pd.testing.assert_frame_equal(result_df, expected_df)

def test_impute_single_feature_continuous_median():
    df = pd.DataFrame({'feature': [1, 2, None, 4, 5, 100]})
    manager = SingleImputationPandas("median", column="feature")
    result_df = manager.fit_transform(df.copy())
    expected_df = pd.DataFrame({'feature': [1, 2, 4, 4, 5,  100]}, dtype=float)  # Match dtype to float64

    pd.testing.assert_frame_equal(result_df, expected_df)

def test_impute_single_feature_categorical_most_frequent():
    df = pd.DataFrame({'feature': ['a', 'b', None, 'a', 'b']})
    manager = SingleImputationPandas("most_frequent", column="feature")
    result_df = manager.fit_transform(df.copy())
    expected_df = pd.DataFrame({'feature': ['a', 'b', 'a', 'a', 'b']})

    pd.testing.assert_frame_equal(result_df, expected_df)

def test_impute_single_feature_with_auto_strategy():
    df = pd.DataFrame({'feature': [1, 2, None, 4, 5, 100]})
    manager = SingleImputationPandas("auto", column="feature")
    result_df = manager.fit_transform(df.copy())
    expected_df = pd.DataFrame({'feature': [1, 2, 4, 4, 5,  100]}, dtype=float)  # Match dtype to float64


    pd.testing.assert_frame_equal(result_df, expected_df)

def test_impute_single_feature_non_existent_feature():
    df = pd.DataFrame({'feature': [1, 2, 3]})
    manager = SingleImputationPandas("mean", column="non_existent")

    with pytest.raises(ValueError, match="Column 'non_existent' not found in the DataFrame."):
        manager.fit_transform(df.copy())


def test_impute_single_feature_no_missing_values():
    df = pd.DataFrame({'feature': [1, 2, 3]})
    manager = SingleImputationPandas("mean", column="feature")
    result_df = manager.fit_transform(df.copy())
    expected_df = df.copy()  # No imputation should have been done

    pd.testing.assert_frame_equal(result_df, expected_df)


def test_impute_single_feature_with_fill_value():
    df = pd.DataFrame({'feature': [1, None, 3]})
    manager = SingleImputationPandas("constant", column="feature", fill_value=99)
    result_df = manager.fit_transform(df.copy())
    expected_df = pd.DataFrame({'feature': [1, 99, 3]}, dtype=float)  # Ensure dtype matches with float

    pd.testing.assert_frame_equal(result_df, expected_df)

def test_manager_registry_before_fit_is_empty():
    manager = SingleImputationPandas("mean", column="feature")
    assert manager.imputers == {}


def test_manager_registry_after_fit_contains_handler():
    df = pd.DataFrame({'feature': [1, 2, None, 4, 5]})
    manager = SingleImputationPandas("mean", column="feature")
    manager.fit_transform(df.copy())
    imputer = manager.imputers["feature"]

    assert isinstance(imputer, SimpleImputerWrapper)


def test_impute_single_feature_linear_interpolation():
    df = pd.DataFrame({'feature': [1, None, 3, None, 5]})
    manager = SingleImputationPandas("interpolate", column="feature")
    result_df = manager.fit_transform(df.copy())
    expected_df = pd.DataFrame({'feature': [1, 2, 3, 4, 5]}, dtype=float)  # Match dtype to float64

    pd.testing.assert_frame_equal(result_df, expected_df)


def test_manager_selects_categorical_and_directional_handlers():
    categorical_df = pd.DataFrame({'feature': ['a', None, 'b']})
    categorical_manager = SingleImputationPandas("most_frequent", column="feature")
    categorical_manager.fit(categorical_df.copy())
    assert isinstance(categorical_manager.imputers["feature"], SingleCategoricalImputer)

    directional_df = pd.DataFrame({'feature': [1, None, 3]})
    directional_manager = SingleImputationPandas("forwardfill", column="feature")
    directional_manager.fit(directional_df.copy())
    assert isinstance(directional_manager.imputers["feature"], DirectionFillImputer)


def test_manager_selects_interpolation_handler():
    df = pd.DataFrame({'feature': [1, None, 3]})
    manager = SingleImputationPandas("interpolate", column="feature")
    manager.fit(df.copy())
    assert isinstance(manager.imputers["feature"], LinearInterpolationImputerPandas)

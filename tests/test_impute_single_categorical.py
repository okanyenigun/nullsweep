import pytest
import pandas as pd
from nullsweep.impute.single.pandas_engine.categorical import SingleCategoricalImputer

def test_imputer_initialization_invalid_strategy():
    with pytest.raises(ValueError, match="Strategy must be one of 'most_frequent', 'constant', or 'least_frequent'"):
        SingleCategoricalImputer(column="feature", strategy="invalid_strategy")

def test_imputer_initialization_default_strategy():
    imputer = SingleCategoricalImputer(column="feature")
    assert imputer.column == "feature"
    assert imputer.strategy == "most_frequent"
    assert imputer.fill_value is None

def test_fit_empty_dataframe():
    imputer = SingleCategoricalImputer(column="feature")
    df = pd.DataFrame({"feature": []})
    with pytest.raises(ValueError, match="No non-missing values to compute the most frequent value"):
        imputer.fit(df)

def test_fit_most_frequent():
    imputer = SingleCategoricalImputer(column="feature", strategy="most_frequent")
    df = pd.DataFrame({"feature": ['a', 'b', 'a', None, 'b', 'a']})
    imputer.fit(df)
    assert imputer.impute_value == 'a'

def test_fit_least_frequent():
    imputer = SingleCategoricalImputer(column="feature", strategy="least_frequent")
    df = pd.DataFrame({"feature": ['a', 'b', 'a', None, 'b', 'b']})
    imputer.fit(df)
    assert imputer.impute_value == 'a'

def test_fit_constant_value():
    imputer = SingleCategoricalImputer(column="feature", strategy="constant", fill_value="missing")
    df = pd.DataFrame({"feature": ['a', 'b', None, 'b', 'a']})
    imputer.fit(df)
    assert imputer.impute_value == "missing"

def test_transform_without_fit():
    imputer = SingleCategoricalImputer(column="feature", strategy="most_frequent")
    df = pd.DataFrame({"feature": [None, 'a', 'b']})
    with pytest.raises(ValueError, match="The imputer has not been fitted yet. Call 'fit' first."):
        imputer.transform(df)

def test_transform_most_frequent():
    imputer = SingleCategoricalImputer(column="feature", strategy="most_frequent")
    df = pd.DataFrame({"feature": ['a', 'b', 'a', None, 'b', 'a']})
    imputer.fit(df)
    transformed = imputer.transform(df.copy())
    expected = pd.DataFrame({"feature": ['a', 'b', 'a', 'a', 'b', 'a']})
    pd.testing.assert_frame_equal(transformed, expected)

def test_transform_least_frequent():
    imputer = SingleCategoricalImputer(column="feature", strategy="least_frequent")
    df = pd.DataFrame({"feature": ['a', 'b', 'a', None, 'b', 'b']})
    imputer.fit(df)
    transformed = imputer.transform(df.copy())
    expected = pd.DataFrame({"feature": ['a', 'b', 'a', 'a', 'b', 'b']})
    pd.testing.assert_frame_equal(transformed, expected)

def test_transform_constant_value():
    imputer = SingleCategoricalImputer(column="feature", strategy="constant", fill_value="missing")
    df = pd.DataFrame({"feature": ['a', 'b', None, 'b', 'a']})
    imputer.fit(df)
    transformed = imputer.transform(df.copy())
    expected = pd.DataFrame({"feature": ['a', 'b', 'missing', 'b', 'a']})
    pd.testing.assert_frame_equal(transformed, expected)

def test_fit_transform_most_frequent():
    imputer = SingleCategoricalImputer(column="feature", strategy="most_frequent")
    df = pd.DataFrame({"feature": ['a', 'b', None, 'b', 'a']})
    transformed = imputer.fit_transform(df.copy())
    expected = pd.DataFrame({"feature": ['a', 'b', 'a', 'b', 'a']})
    pd.testing.assert_frame_equal(transformed, expected)

def test_transform_dataframe_from_numpy_array():
    imputer = SingleCategoricalImputer(column="feature", strategy="most_frequent")
    df = pd.DataFrame({"feature": ['a', 'b', None, 'b', 'a']})
    imputer.fit(df)
    transformed = imputer.transform(df.copy())
    expected = pd.DataFrame({"feature": ['a', 'b', 'a', 'b', 'a']})
    pd.testing.assert_frame_equal(transformed, expected)

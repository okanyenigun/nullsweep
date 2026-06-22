import pytest

pytest.importorskip("sklearn")

import pandas as pd

from nullsweep.api import impute_nulls
from nullsweep.impute.multi.knn.pandas_engine.knn import KNNImputerWrapper
from nullsweep.impute.multi.mice.pandas_engine.mice import MICEImputer


def test_knn_single_target_uses_complete_numeric_predictors():
    df = pd.DataFrame(
        {
            "target": [1.0, None, 9.0, None],
            "context": [1.0, 1.2, 9.0, 9.2],
            "label": ["a", "b", "c", "d"],
        }
    )

    imputer = KNNImputerWrapper(column="target", n_neighbors=1).fit(df)
    result = imputer.transform(df)

    assert imputer.target_columns == ["target"]
    assert imputer.feature_columns == ["target", "context"]
    assert result["target"].isna().sum() == 0
    assert result.loc[1, "target"] == pytest.approx(1.0)
    assert result.loc[3, "target"] == pytest.approx(9.0)
    assert result["label"].tolist() == df["label"].tolist()


def test_knn_public_api_uses_complete_numeric_predictors():
    df = pd.DataFrame(
        {
            "target": [1.0, None, 9.0, None],
            "context": [1.0, 1.2, 9.0, 9.2],
        }
    )

    result = impute_nulls(
        df,
        column="target",
        strategy="knn",
        n_neighbors=1,
    )

    assert result.loc[1, "target"] == pytest.approx(1.0)
    assert result.loc[3, "target"] == pytest.approx(9.0)


def test_mice_single_target_uses_complete_numeric_predictors():
    df = pd.DataFrame(
        {
            "target": [2.0, None, 6.0, None, 10.0, 12.0],
            "context": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
            "complete": [10.0, 20.0, 30.0, 40.0, 50.0, 60.0],
            "label": ["a", "b", "c", "d", "e", "f"],
        }
    )

    imputer = MICEImputer(column="target", max_iter=5, random_state=0).fit(df)
    result = imputer.transform(df)

    assert imputer.target_columns == ["target"]
    assert imputer.feature_columns == ["target", "context", "complete"]
    assert result["target"].isna().sum() == 0
    assert result["label"].tolist() == df["label"].tolist()


def test_knn_rejects_non_numeric_targets():
    df = pd.DataFrame(
        {
            "target": ["x", None, "z"],
            "context": [1.0, 2.0, 3.0],
        }
    )

    with pytest.raises(ValueError, match="numeric target columns only"):
        KNNImputerWrapper(column="target").fit(df)


def test_mice_rejects_non_numeric_targets():
    df = pd.DataFrame(
        {
            "target": ["x", None, "z"],
            "context": [1.0, 2.0, 3.0],
        }
    )

    with pytest.raises(ValueError, match="numeric target columns only"):
        MICEImputer(column="target").fit(df)


def test_column_none_rejects_mixed_missing_targets_explicitly():
    df = pd.DataFrame(
        {
            "numeric_target": [1.0, None, 3.0],
            "categorical_target": ["x", None, "z"],
            "context": [10.0, 20.0, 30.0],
        }
    )

    with pytest.raises(ValueError, match="numeric target columns only"):
        KNNImputerWrapper().fit(df)

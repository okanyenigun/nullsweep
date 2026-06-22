import pandas as pd
import pytest

from nullsweep.config import get_dataframe_engine, is_supported_dataframe


class FakeDaskDataFrame:
    __module__ = "dask.dataframe.core"


class FakeSparkDataFrame:
    __module__ = "pyspark.sql.dataframe"


class FakePolarsDataFrame:
    __module__ = "polars.dataframe.frame"


def test_pandas_is_the_default_supported_engine():
    assert get_dataframe_engine(pd.DataFrame({"value": [1]})) == "pandas"


def test_polars_engine_is_detected_without_eager_import():
    assert get_dataframe_engine(FakePolarsDataFrame()) == "polars"


@pytest.mark.parametrize("df", [FakeDaskDataFrame(), FakeSparkDataFrame()])
def test_dask_and_spark_are_no_longer_supported_engines(df):
    assert is_supported_dataframe(df) is False

    with pytest.raises(TypeError, match="pandas DataFrame|polars"):
        get_dataframe_engine(df)

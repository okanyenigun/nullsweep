from typing import Any, Dict, Tuple
from ..config import DataType, get_dataframe_engine
from ..utils.optional import import_optional_class


class DatasetPatternManager:
    """
    A class to manage and detect patterns in datasets using various approaches.

    Attributes:
        _decider (Dict[str, Dict[str, ADataFramePatternDetector]]): A dictionary mapping approach names to their corresponding classes.
    """

    def __init__(self):
        self._decider = {
            "coarse": {
                "pandas": ("nullsweep.patterns.monotone.pandas_engine", "PandasDFPatternDetector", "pandas"),
                "polars": ("nullsweep.patterns.monotone.polars_engine", "PolarsDFPatternDetector", "polars"),
                "dask": ("nullsweep.patterns.monotone.dask_engine", "DaskDFPatternDetector", "dask"),
                "pyspark": ("nullsweep.patterns.monotone.spark_engine", "SparkDFPatternDetector", "spark"),
            }
        }

    def detect_pattern(self, approach: str, df: DataType, **kwargs) -> Tuple[str, Dict[str, Any]]:
        """
        Detects the pattern in the dataset using the chosen approach.

        Args:
            approach (str): The approach to use for detection (e.g., "coarse").
            df (DataType): The DataFrame containing the data.
            **kwargs: Additional keyword arguments to pass to the approach class.

        Returns:
            Tuple[str, Dict[str, Any]]: A tuple containing the detected pattern and the detailed result.

        Raises:
            ValueError: If the specified approach is not supported.
        """
        engine = get_dataframe_engine(df)

        if approach not in self._decider:
            raise ValueError(
                f"Unsupported approach '{approach}'. Supported approaches are: {list(self._decider.keys())}")

        service_definition = self._decider.get(approach).get(engine)

        if service_definition is None:
            raise ValueError(f"Unsupported engine '{engine}' for approach '{approach}'"
                             f"Supported engines are: {list(self._decider.get(approach).keys())}")

        module_path, class_name, extra = service_definition
        service_instance = import_optional_class(module_path, class_name, extra, "Global pattern detection")
        service = service_instance(df, **kwargs)
        pattern, data = service.detect_pattern()

        return pattern, data

from typing import Any, Dict, Tuple
from ...config import DataType, get_dataframe_engine
from ...utils.optional import import_optional_class


MAR_EVIDENCE = "MAR_evidence"
UNDETERMINED = "undetermined"


class MarBasedDetection:
    """
    A class to decide the missing data pattern detection method and determine the pattern.
    
    Attributes:
        _methods (Dict[str, Dict[str, MarTypeLogisticDetector]]): A dictionary mapping method names to their corresponding classes.
    """

    def __init__(self):
        self._methods: Dict[str, Any] = {
            "logistic": {
                "pandas": ("nullsweep.patterns.mar.pandas_lr", "MarLRPandas", "stats"),
                "polars": ("nullsweep.patterns.mar.polars_lr", "MarLRPolars", "stats"),
                "dask": ("nullsweep.patterns.mar.dask_lr", "MarLRDask", "stats"),
                "pyspark": ("nullsweep.patterns.mar.spark_lr", "MarLRSpark", "stats"),
            },
        }

    def decide(self, method: str, df: DataType, feature: str, **kwargs) -> Tuple[str, Dict[str, Any]]:
        """
        Decides the missing data pattern based on the specified method.
        
        Args:
            method (str): The method to use for detection (e.g., "logistic").
            df (DataType): The DataFrame containing the data.
            feature (str): The feature/column to check for missing data patterns.
            **kwargs: Additional keyword arguments to pass to the method class.
        
        Returns:
            Tuple[str, Dict[str, Any]]: A tuple containing the detected pattern
                ("MAR_evidence" or "undetermined") and the detailed result.
        
        Raises:
            ValueError: If the specified method is not supported.
        """
        if method not in self._methods:
            raise ValueError(f"Unsupported method '{method}'. Supported methods are: {list(self._methods.keys())}")
        
        engine = get_dataframe_engine(df)

        if engine not in self._methods.get(method):
            raise ValueError(f"Unsupported engine '{engine}' for method '{method}'." 
                             f"Supported engines are: {list(self._methods.get(method).keys())}")
        
        service_definition = self._methods.get(method).get(engine)
        module_path, class_name, extra = service_definition
        service_instance = import_optional_class(module_path, class_name, extra, "MAR detection")
        service = service_instance(df, feature, **kwargs)

        flag, data = service.detect_pattern()

        pattern = MAR_EVIDENCE if flag else UNDETERMINED

        return pattern, data

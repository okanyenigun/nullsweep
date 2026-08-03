from typing import Any, Dict, Tuple
from .monotone.pandas_engine import PandasDFPatternDetector
from .monotone.polars_engine import PolarsDFPatternDetector
from ..config import DataType, get_engine


class DatasetPatternManager:
    """
    Manages dataset pattern detection for different DataFrame engines (pandas or polars).
    """

    def __init__(self):
        self.registry = {
            "pandas": PandasDFPatternDetector,
            "polars": PolarsDFPatternDetector,
        }

    def detect_pattern(self, df: DataType, **kwargs) -> Tuple[str, Dict[str, Any]]:
        """
        Detects the pattern of missing data in the provided DataFrame.

        Args:
            df (DataType): The DataFrame to analyze for missing data patterns.

        Raises:
            TypeError: If 'df' is not a supported DataFrame type.
            NotImplementedError: If no pattern detector is registered for the DataFrame engine.

        Returns:
            Tuple[str, Dict[str, Any]]: A tuple containing the type of missing data pattern detected and additional details.
        """
        if df is None:
            raise TypeError("'df' must not be None.")
        engine = get_engine(df)
        service_instance = self.registry.get(engine)
        if service_instance is None:
            raise NotImplementedError(
                f"No pattern detector registered for engine '{engine}'."
            )

        service = service_instance(df, **kwargs)
        return service.detect_pattern()

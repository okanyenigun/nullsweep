from typing import Any, Dict, Tuple
from .monotone.pandas_engine import PandasDFPatternDetector
from .monotone.polars_engine import PolarsDFPatternDetector
from ..config import DataType, get_engine


class DatasetPatternManager:
    def __init__(self):
        self.registry = {
            "pandas": PandasDFPatternDetector,
            "polars": PolarsDFPatternDetector,
        }

    def detect_pattern(self, df: DataType, **kwargs) -> Tuple[str, Dict[str, Any]]:
        engine = get_engine(df)
        service_instance = self.registry.get(engine)
        if service_instance is None:
            raise TypeError(f"Unsupported engine: {engine}")

        service = service_instance(df, **kwargs)
        return service.detect_pattern()

from typing import Any, Dict, Tuple
from .mar.pandas_lr import MarLRPandas
from .mar.polars_lr import MarLRPolars
from ..config import DataType, get_engine


class FeaturePatternManager:
    """
    Screens a feature's missingness for MAR evidence via logistic regression,
    dispatching to the engine-specific detector.
    """

    def __init__(self):
        self.registry = {
            "pandas": MarLRPandas,
            "polars": MarLRPolars,
        }

    def detect_pattern(
        self, df: DataType, feature: str, **kwargs
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Decides the missing data pattern for the given feature.

        Args:
            df (DataType): The DataFrame containing the data.
            feature (str): The feature/column to check for missing data patterns.
            **kwargs: Additional keyword arguments to pass to the detector class.

        Returns:
            Tuple[str, Dict[str, Any]]: A tuple containing the detected pattern
                ("MAR_evidence" or "undetermined") and the detailed result.
        """
        engine = get_engine(df)
        service_instance = self.registry.get(engine)
        if service_instance is None:
            raise TypeError(f"Unsupported engine: {engine}")

        service = service_instance(df, feature, **kwargs)

        flag, data = service.detect_pattern()

        return ("MAR_evidence" if flag else "undetermined"), data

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
        if df is None:
            raise TypeError("'df' must not be None.")
        if feature is None:
            raise TypeError("'feature' must not be None.")
        if not isinstance(feature, str):
            raise TypeError(
                f"'feature' must be a string, got {type(feature).__name__}."
            )
        if not feature.strip():
            raise ValueError("'feature' must not be an empty string.")
        engine = get_engine(df)
        if feature not in df.columns:
            raise ValueError(f"Feature '{feature}' not found in DataFrame columns.")
        service_instance = self.registry.get(engine)
        if service_instance is None:
            raise NotImplementedError(
                f"No MAR detector registered for engine '{engine}'."
            )

        service = service_instance(df, feature, **kwargs)

        flag, data = service.detect_pattern()

        return ("MAR_evidence" if flag else "undetermined"), data

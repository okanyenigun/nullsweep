import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from ....utils.structs import Structs
from ....utils.decorators import series_to_pandas


class SingleImputationStrategyDecider:
    """
    A class to decide the appropriate imputation strategy for a given pandas Series.
    """

    _REQUIRED_THRESHOLD_KEYS = frozenset({"skewness", "sporadic"})

    def __init__(
        self,
        thresholds: Optional[Dict[str, Any]] = None,
        allow_ordered_interpolation: bool = False,
        detect_numeric_categorical: bool = True,
        categorical_max_cardinality: int = 20,
        categorical_min_samples: int = 20,
        categorical_unique_ratio: float = 0.5,
    ):
        """
        Initialize the SingleImputationStrategyDecider instance.

        Args:
            thresholds (Optional[Dict[str, Any]], optional): The thresholds for deciding imputation strategies. Defaults to None.
            allow_ordered_interpolation (bool, optional): Whether to allow ordered interpolation for date columns. Defaults to False.
            detect_numeric_categorical (bool, optional): Whether to detect numeric columns that are actually categorical. Defaults to True.
            categorical_max_cardinality (int, optional): The maximum number of unique values for a numeric column to be considered categorical. Defaults to 20.
            categorical_min_samples (int, optional): The minimum number of samples required to consider a numeric column as categorical. Defaults to 20.
            categorical_unique_ratio (float, optional): The maximum ratio of unique values to total samples for a numeric column to be considered categorical. Defaults to 0.5.
        """
        if thresholds is not None:
            if not isinstance(thresholds, dict):
                raise TypeError("'thresholds' must be a dict or None.")
            missing_keys = self._REQUIRED_THRESHOLD_KEYS - thresholds.keys()
            if missing_keys:
                raise ValueError(
                    f"'thresholds' is missing required key(s): {sorted(missing_keys)}. "
                    f"Required keys: {sorted(self._REQUIRED_THRESHOLD_KEYS)}"
                )
        if not isinstance(allow_ordered_interpolation, bool):
            raise TypeError("'allow_ordered_interpolation' must be a bool.")
        if not isinstance(detect_numeric_categorical, bool):
            raise TypeError("'detect_numeric_categorical' must be a bool.")
        if (
            not isinstance(categorical_max_cardinality, int)
            or isinstance(categorical_max_cardinality, bool)
            or categorical_max_cardinality <= 0
        ):
            raise ValueError(
                "'categorical_max_cardinality' must be a positive integer."
            )
        if (
            not isinstance(categorical_min_samples, int)
            or isinstance(categorical_min_samples, bool)
            or categorical_min_samples <= 0
        ):
            raise ValueError("'categorical_min_samples' must be a positive integer.")
        if not isinstance(categorical_unique_ratio, float) or not (
            0.0 < categorical_unique_ratio <= 1.0
        ):
            raise ValueError("'categorical_unique_ratio' must be a float in (0, 1].")

        self._default_thresholds = {"skewness": 0.5, "sporadic": 0.2}
        self._thresholds = (
            thresholds if thresholds is not None else self._default_thresholds
        )
        self.allow_ordered_interpolation = allow_ordered_interpolation
        self.detect_numeric_categorical = detect_numeric_categorical
        self.categorical_max_cardinality = categorical_max_cardinality
        self.categorical_min_samples = categorical_min_samples
        self.categorical_unique_ratio = categorical_unique_ratio

    @series_to_pandas
    def decide_imputation_strategy(self, series: pd.Series) -> str:
        """
        Decides the imputation strategy for a given pandas Series

        Args:
            series (pd.Series): The pandas Series to be analyzed.

        Returns:
            str: The imputation strategy to be used.
        """
        if not isinstance(series, pd.Series):
            raise TypeError(f"Expected a pandas Series, got {type(series).__name__}.")

        feature_type = Structs.detect_series_type(series)

        if feature_type == "continuous":
            if self._is_discrete_categorical(series):
                return "most_frequent"
            return self._decide_continuous_imputation(series)
        elif feature_type == "categorical":
            return "most_frequent"
        elif feature_type == "date":
            return "interpolate"
        raise RuntimeError(  # pragma: no cover
            f"Unhandled feature type '{feature_type}' returned by detect_series_type. "
            "This is a bug — please report it."
        )

    def _is_discrete_categorical(self, series: pd.Series) -> bool:
        """
        Heuristic test for a numeric column that is really a categorical code.

        A column is treated as an integer-coded categorical when content-aware
        signals agree: there is enough data to judge, the values are whole
        numbers (or boolean), the number of distinct values is small in absolute
        terms, and those values repeat rather than being mostly unique. Genuine
        continuous columns (e.g. ``[1, 2, 3, 4, 100]``, ages, measurements) fail
        at least one of these checks and stay continuous.

        Args:
            series (pd.Series): The pandas Series to analyze.

        Returns:
            bool: True if the column looks like an integer-coded categorical.
        """
        if not self.detect_numeric_categorical:
            return False

        if isinstance(series, np.ndarray):
            series = pd.Series(series.flatten())

        non_missing = series.dropna()
        n_observed = len(non_missing)

        # Too little data to distinguish a code from a measurement.
        if n_observed < self.categorical_min_samples:
            return False

        # Booleans are categorical by nature.
        if pd.api.types.is_bool_dtype(series):
            return True

        if not pd.api.types.is_numeric_dtype(series):
            return False

        # Every observed value must be a whole number (int dtype or integral float).
        if not pd.api.types.is_integer_dtype(series):
            values = non_missing.to_numpy()
            if not np.all(np.isfinite(values)):
                return False
            if not np.all(values == np.round(values)):
                return False

        n_unique = non_missing.nunique()

        # Few distinct values, both absolutely and relative to sample size.
        if n_unique > self.categorical_max_cardinality:
            return False
        if n_unique / n_observed > self.categorical_unique_ratio:
            return False

        return True

    def _decide_continuous_imputation(self, series: pd.Series) -> str:
        """
        Decides whether to use mean, median, or linear interpolation based on the distribution of the data.

        Args:
            series (pd.Series): The pandas Series to analyze.

        Returns:
            str: 'mean', 'median', or 'interpolate' based on the analysis.
        """
        # Convert to pandas Series if input is a NumPy array
        if isinstance(series, np.ndarray):
            series = pd.Series(series.flatten())

        if self._is_time_series(series) and self._has_sporadic_missing_values(series):
            return "interpolate"

        non_missing = series.dropna()
        if non_missing.empty:
            return "median"

        series_skewness = non_missing.skew()

        skewness_threshold = self._thresholds["skewness"]

        if abs(series_skewness) < skewness_threshold:
            return "mean"
        else:
            return "median"

    def _is_time_series(self, series: pd.Series) -> bool:
        """
        Checks if the series has a time-like index, or if ordered-index
        interpolation has been explicitly enabled.

        Args:
            series (pd.Series): The pandas Series to analyze.

        Returns:
            bool: True if the series should be treated as ordered, False otherwise.
        """
        index = series.index
        has_time_index = pd.api.types.is_datetime64_any_dtype(
            index
        ) or pd.api.types.is_timedelta64_dtype(index)
        return has_time_index or (
            self.allow_ordered_interpolation and index.is_monotonic_increasing
        )

    def _has_sporadic_missing_values(self, series: pd.Series) -> bool:
        """
        Checks if the missing values in the series are sporadic.

        Args:
            series (pd.Series): The pandas Series to analyze.

        Returns:
            bool: True if missing values are sporadic, False if they are clustered or numerous.
        """
        missing_ratio = series.isna().mean()
        sparsity_threshold = self._thresholds["sporadic"]
        return missing_ratio < sparsity_threshold

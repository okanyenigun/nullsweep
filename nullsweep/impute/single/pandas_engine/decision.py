import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from ....utils.structs import Structs
from ....utils.decorators import series_to_pandas


class SingleImputationStrategyDecider:

    def __init__(
        self,
        thresholds: Optional[Dict[str, Any]] = None,
        allow_ordered_interpolation: bool = False,
        detect_numeric_categorical: bool = True,
        categorical_max_cardinality: int = 20,
        categorical_min_samples: int = 20,
        categorical_unique_ratio: float = 0.5,
    ):
        self._default_thresholds = {
            "skewness": 0.5,
            "sporadic": 0.2
        }
        self._thresholds = thresholds if thresholds else self._default_thresholds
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

        feature_type = Structs.detect_series_type(series)

        if feature_type == "continuous":
            # Numeric dtype alone does not guarantee a continuous variable: an
            # integer/boolean code (e.g. 0/1/2) is a categorical masquerading as
            # numeric, and mean/median-imputing it produces meaningless values
            # like 1.3. Fall back to the most frequent value for such columns.
            if self._is_discrete_categorical(series):
                return "most_frequent"
            return self._decide_continuous_imputation(series)
        elif feature_type == "categorical":
            return "most_frequent"
        elif feature_type == "date":
            return "interpolate"
        return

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
        has_time_index = (
            pd.api.types.is_datetime64_any_dtype(index)
            or pd.api.types.is_timedelta64_dtype(index)
        )
        return has_time_index or (
            self.allow_ordered_interpolation
            and index.is_monotonic_increasing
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

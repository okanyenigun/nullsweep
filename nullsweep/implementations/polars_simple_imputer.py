import polars as pl
from typing import Optional, Union


class PolarsImputer:
    """
    A simple imputer for Polars Series that handles missing values based on a specified strategy.
    """

    _VALID_STRATEGIES = ("mean", "median", "most_frequent", "constant")

    def __init__(
        self,
        strategy: str = "mean",
        fill_value: Optional[Union[int, float, str]] = None,
    ):
        """
        Initialize the imputer.

        Args:
            strategy: The imputation strategy. Supported strategies are:
                      'mean', 'median', 'most_frequent', 'constant'.
            fill_value: The value to use for imputation when strategy is 'constant'.
        """
        if not isinstance(strategy, str):
            raise TypeError(
                f"'strategy' must be a string, got {type(strategy).__name__}."
            )
        if strategy not in self._VALID_STRATEGIES:
            raise ValueError(
                f"Invalid strategy '{strategy}'. Choose from {list(self._VALID_STRATEGIES)}."
            )
        if fill_value is not None and not isinstance(fill_value, (int, float, str)):
            raise TypeError(
                f"'fill_value' must be an int, float, str, or None, "
                f"got {type(fill_value).__name__}."
            )
        self.strategy = strategy
        self.fill_value = fill_value
        self.imputation_value = (
            None  # Stores the computed value for the column during fit
        )
        self._fitted = False

    def fit(self, column: pl.Series):
        """
        Compute the imputation value for the column based on the strategy.

        Args:
            column: The Polars Series (column) to fit the imputer on.
        """
        if not isinstance(column, pl.Series):
            raise TypeError(f"Expected a Polars Series, got {type(column).__name__}.")
        if self.strategy in ("mean", "median") and not column.dtype.is_numeric():
            raise TypeError(
                f"Strategy '{self.strategy}' requires a numeric series, "
                f"but got dtype '{column.dtype}'."
            )

        if self.strategy == "mean":
            self.imputation_value = column.mean()
        elif self.strategy == "median":
            self.imputation_value = column.median()
        elif self.strategy == "most_frequent":
            # Drop nulls before computing the mode: a null is never a valid fill
            # value, and on an all-unique column `mode()` returns every value
            # (including null) tied, so `.first()` could otherwise pick null.
            # Sorting makes the tie-break deterministic (smallest wins).
            self.imputation_value = column.drop_nulls().mode().sort().first()
        elif self.strategy == "constant":
            if self.fill_value is None:
                raise ValueError("fill_value must be provided for strategy 'constant'.")
            self.imputation_value = self.fill_value

        self._fitted = True
        return self

    def transform(self, column: pl.Series) -> pl.Series:
        """
        Impute missing values in the column using the computed imputation value.

        Args:
            column: The Polars Series (column) to transform.

        Returns:
            The transformed Polars Series with missing values imputed.
        """
        if not isinstance(column, pl.Series):
            raise TypeError(f"Expected a Polars Series, got {type(column).__name__}.")
        if not self._fitted:
            raise RuntimeError("The imputer has not been fitted yet. Call 'fit' first.")

        if self.imputation_value is None:
            # No usable fill value (e.g. an all-null column): there is nothing to
            # impute from, so leave the column unchanged rather than error.
            return column

        return column.fill_null(self.imputation_value)

    def fit_transform(self, column: pl.Series) -> pl.Series:
        """
        Fit the imputer on the column and transform it in one step.

        Args:
            column: The Polars Series (column) to fit and transform.

        Returns:
            The transformed Polars Series with missing values imputed.
        """
        return self.fit(column).transform(column)

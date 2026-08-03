import polars as pl
from typing import Any
from ....implementations.polars_simple_imputer import PolarsImputer
from ....bases.handler import AHandler


class SimpleImputerWrapperPolars(AHandler):
    """
    A wrapper class for the PolarsImputer to handle single column imputation in a Polars DataFrame.
    """

    def __init__(
        self, column: str, strategy="most_frequent", fill_value: Any = None
    ) -> None:
        """
        Initialize the SimpleImputerWrapperPolars instance.

        Args:
            column (str): The name of the column to impute.
            strategy (str, optional): The imputation strategy to use. Defaults to "most_frequent".
            fill_value (Any, optional): The value to use for imputation when strategy is "constant". Defaults to None.

        Raises:
            TypeError: If 'column' is not a non-empty string.
        """
        if not isinstance(column, str) or not column:
            raise TypeError("`column` must be a non-empty string.")
        self.column = column
        self.strategy = strategy
        self.fill_value = fill_value
        self.imputer = PolarsImputer(strategy=strategy, fill_value=fill_value)
        self.is_fitted = False

    def fit(self, df: pl.DataFrame) -> "SimpleImputerWrapperPolars":
        """
        Fit the SimpleImputerWrapperPolars instance to the specified column in the Polars DataFrame.

        Args:
            df (pl.DataFrame): The Polars DataFrame containing the column to fit.

        Raises:
            TypeError: If 'df' is not a Polars DataFrame.
            ValueError: If the specified column is not found in the DataFrame.

        Returns:
            SimpleImputerWrapperPolars: The fitted imputer instance.
        """
        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__}.")
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")
        self.imputer.fit(df[self.column])
        self.is_fitted = True
        return self

    def transform(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Transform the specified column in the Polars DataFrame using the fitted imputer.

        Args:
            df (pl.DataFrame): The Polars DataFrame containing the column to transform.

        Raises:
            TypeError: If 'df' is not a Polars DataFrame.
            RuntimeError: If the imputer has not been fitted yet.
            ValueError: If the specified column is not found in the DataFrame.

        Returns:
            pl.DataFrame: The transformed Polars DataFrame with the specified column imputed.
        """
        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__}.")
        if not self.is_fitted:
            raise RuntimeError(
                "This SimpleImputerWrapperPolars instance is not fitted yet. Call 'fit' before calling 'transform'."
            )
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")
        # Apply the imputer and update the column
        imputed_column = self.imputer.transform(df[self.column])
        df = df.with_columns(imputed_column.alias(self.column))
        return df

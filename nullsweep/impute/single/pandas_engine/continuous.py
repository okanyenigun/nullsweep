import pandas as pd
from typing import Any
from ....bases.handler import AHandler


class SimpleImputerWrapper(AHandler):
    """
    A pandas implementation for simple single-column imputations.
    """

    def __init__(
        self, column: str, strategy="most_frequent", fill_value: Any = None
    ) -> None:
        """
        Args:
            column (str): The name of the column to impute.
            strategy (str, optional): The imputation strategy to use. Defaults to "most_frequent". Choices are "mean", "median", "most_frequent", or "constant".
            fill_value (Any, optional): The value to use for imputation when strategy is "constant". Defaults to None.
        """
        if not isinstance(strategy, str):
            raise TypeError("'strategy' must be a string.")
        if strategy not in {"mean", "median", "most_frequent", "constant"}:
            raise ValueError(
                "Strategy must be one of 'mean', 'median', 'most_frequent', or 'constant'"
            )
        if not isinstance(column, str) or not column:
            raise TypeError("'column' must be a non-empty string.")

        self.column = column
        self.strategy = strategy
        self.fill_value = fill_value
        self.impute_value = None

    def fit(self, df: pd.DataFrame) -> "SimpleImputerWrapper":
        """
        Fit the SimpleImputerWrapper to the DataFrame.

        Args:
            df (pd.DataFrame): The DataFrame to fit the SimpleImputerWrapper to.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If the specified column is not found in the DataFrame.
            ValueError: If the column has no non-missing values to compute the mean.
            ValueError: If the column has no non-missing values to compute the median.
            ValueError: If the column has no non-missing values to compute the most frequent value.
            ValueError: If 'fill_value' is not specified for the 'constant' strategy.

        Returns:
            SimpleImputerWrapper: The fitted SimpleImputerWrapper instance.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")

        series = df[self.column].dropna()
        if self.strategy in ("mean", "median") and series.empty:
            raise ValueError(
                f"Column '{self.column}' has no non-missing values "
                f"to compute the {self.strategy}."
            )
        if self.strategy == "mean":
            self.impute_value = series.mean()
        elif self.strategy == "median":
            self.impute_value = series.median()
        elif self.strategy == "most_frequent":
            if series.empty:
                raise ValueError(
                    "No non-missing values to compute the most frequent value."
                )
            self.impute_value = series.mode().iloc[0]
        elif self.strategy == "constant":
            if self.fill_value is None:
                raise ValueError(
                    "`fill_value` must be specified for the 'constant' strategy."
                )
            self.impute_value = self.fill_value

        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the DataFrame by imputing missing values in the specified column.

        Args:
            df (pd.DataFrame): The DataFrame to transform using the fitted SimpleImputerWrapper.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If the specified column is not found in the DataFrame.
            ValueError: If the imputer has not been fitted yet.

        Returns:
            pd.DataFrame: The transformed DataFrame with imputed values.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")
        if self.impute_value is None:
            raise ValueError("The imputer has not been fitted yet. Call 'fit' first.")

        result = df.copy()
        result[self.column] = result[self.column].fillna(self.impute_value)
        return result

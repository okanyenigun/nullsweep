import pandas as pd
from typing import Any
from ....bases.handler import AHandler


class SimpleImputerWrapper(AHandler):
    """
    A pandas implementation for simple single-column imputations.
    """

    def __init__(self, column: str, strategy="most_frequent", fill_value: Any = None) -> None:
        """
        Args:
            column (str): The name of the column to impute.
            strategy (str, optional): The imputation strategy to use. Defaults to "most_frequent". Choices are "mean", "median", "most_frequent", or "constant".
            fill_value (Any, optional): The value to use for imputation when strategy is "constant". Defaults to None.
        """
        if strategy not in {"mean", "median", "most_frequent", "constant"}:
            raise ValueError("Strategy must be one of 'mean', 'median', 'most_frequent', or 'constant'")

        self.column = column
        self.strategy = strategy
        self.fill_value = fill_value
        self.impute_value = None

    def fit(self, df: pd.DataFrame) -> 'SimpleImputerWrapper':
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")

        series = df[self.column].dropna()
        if self.strategy == "mean":
            self.impute_value = series.mean()
        elif self.strategy == "median":
            self.impute_value = series.median()
        elif self.strategy == "most_frequent":
            if series.empty:
                raise ValueError("No non-missing values to compute the most frequent value.")
            self.impute_value = series.mode().iloc[0]
        elif self.strategy == "constant":
            if self.fill_value is None:
                raise ValueError("`fill_value` must be specified for the 'constant' strategy.")
            self.impute_value = self.fill_value

        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")

        if self.impute_value is None:
            raise ValueError("The imputer has not been fitted yet. Call 'fit' first.")

        df[self.column] = df[self.column].fillna(self.impute_value)
        return df

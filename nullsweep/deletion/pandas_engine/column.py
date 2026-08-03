import pandas as pd
from typing import List, Union, Optional
from ...bases.handler import AHandler


class ColumnDeleterPandas(AHandler):
    """
    A class to delete columns from a DataFrame.
    """

    def __init__(
        self,
        column: Optional[Union[str, List[str]]] = None,
        threshold: Optional[Union[float, int]] = None,
    ):
        """
        Args:
            column (Optional[Union[str, List[str]]], optional): The column(s) to delete. Defaults to None.
            threshold (Optional[Union[float, int]], optional): The threshold for missing values to trigger deletion. Defaults to None.
        """
        if column is not None:
            if isinstance(column, list):
                if len(column) == 0:
                    raise ValueError("'column' must not be an empty list.")
                if not all(isinstance(c, str) for c in column):
                    raise TypeError("All elements of 'column' must be strings.")
            elif not isinstance(column, str):
                raise TypeError("'column' must be a string or a list of strings.")

        if threshold is not None and not isinstance(threshold, (int, float)):
            raise TypeError("Threshold must be an integer, a float, or None.")
        if isinstance(threshold, float) and not (0 <= threshold <= 1):
            raise ValueError("If threshold is a float, it must be between 0.0 and 1.0.")
        if isinstance(threshold, int) and threshold < 0:
            raise ValueError("If threshold is an integer, it must be non-negative.")

        self.columns = column
        self.threshold = threshold
        self.columns_to_delete = None

    def fit(self, df: pd.DataFrame) -> "ColumnDeleterPandas":
        """
        Fit the ColumnDeleterPandas to the DataFrame.

        Args:
            df (pd.DataFrame): The DataFrame to fit the ColumnDeleterPandas to.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If 'df' has zero rows.

        Returns:
            ColumnDeleterPandas: The fitted ColumnDeleterPandas instance.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        if len(df) == 0:
            raise ValueError("Cannot fit on a DataFrame with zero rows.")

        if self.columns is None:
            missing_counts = df.isnull().sum()
            if self.threshold is None:
                self.columns_to_delete = missing_counts[
                    missing_counts > 0
                ].index.tolist()
            elif isinstance(self.threshold, int):
                self.columns_to_delete = missing_counts[
                    missing_counts >= self.threshold
                ].index.tolist()
            else:
                missing_ratios = missing_counts / len(df)
                self.columns_to_delete = missing_ratios[
                    missing_ratios >= self.threshold
                ].index.tolist()
        else:
            requested = (
                [self.columns] if isinstance(self.columns, str) else list(self.columns)
            )
            self.columns_to_delete = [col for col in requested if col in df.columns]

            if not self.columns_to_delete:
                raise ValueError(
                    f"None of the specified columns {self.columns} exist in the DataFrame."
                )

        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the DataFrame by deleting the specified columns.

        Args:
            df (pd.DataFrame): The DataFrame to transform.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If 'fit()' has not been called yet.
            ValueError: If no columns match the deletion criteria.

        Returns:
            pd.DataFrame: The transformed DataFrame with specified columns deleted.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        if self.columns_to_delete is None:
            raise ValueError("No columns to delete. `fit()` has not been called yet.")
        if not self.columns_to_delete:
            raise ValueError(
                "No columns to delete. `fit()` found no columns matching the deletion criteria."
            )
        return df.drop(columns=self.columns_to_delete)

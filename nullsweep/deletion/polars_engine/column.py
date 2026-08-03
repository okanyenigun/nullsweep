import polars as pl
from typing import List, Union, Optional
from ...bases.handler import AHandler


class ColumnDeleterPolars(AHandler):
    """
    A class to delete columns from a Polars DataFrame.
    """

    def __init__(
        self,
        column: Optional[Union[str, List[str]]] = None,
        threshold: Optional[Union[float, int]] = None,
    ):
        """
        Initialize the ColumnDeleterPolars with the specified column(s) and threshold.

        Args:
            column (Optional[Union[str, List[str]]], optional): The column(s) to consider for deletion. Defaults to None.
            threshold (Optional[Union[float, int]], optional): The threshold for deletion. Defaults to None.

        Raises:
            ValueError: If 'column' is an empty list.
            TypeError: If 'column' is not a string or a list of strings.
            TypeError: If any element of 'column' is not a string.
            TypeError: If 'threshold' is not an integer, a float, or None.
            ValueError: If 'threshold' is a float and not between 0.0 and 1.0.
            ValueError: If 'threshold' is an integer and negative.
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

    def fit(self, df: pl.DataFrame) -> "ColumnDeleterPolars":
        """
        Fit the ColumnDeleterPolars to the DataFrame.

        Args:
            df (pl.DataFrame): The DataFrame to fit the ColumnDeleterPolars to.

        Raises:
            TypeError: If 'df' is not a Polars DataFrame.
            ValueError: If 'df' has zero rows.
            ValueError: If no columns match the deletion criteria.

        Returns:
            ColumnDeleterPolars: The fitted ColumnDeleterPolars instance.
        """
        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__}.")
        if df.height == 0:
            raise ValueError("Cannot fit on a DataFrame with zero rows.")

        if self.columns is None:
            missing_counts = {col: df[col].null_count() for col in df.columns}
            if self.threshold is None:
                self.columns_to_delete = [
                    col for col, count in missing_counts.items() if count > 0
                ]
            elif isinstance(self.threshold, int):
                self.columns_to_delete = [
                    col
                    for col, count in missing_counts.items()
                    if count >= self.threshold
                ]
            else:
                self.columns_to_delete = [
                    col
                    for col, count in missing_counts.items()
                    if count / df.height >= self.threshold
                ]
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

    def transform(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Transform the DataFrame by deleting the specified columns.

        Args:
            df (pl.DataFrame): The DataFrame to transform.

        Raises:
            TypeError: If 'df' is not a Polars DataFrame.
            ValueError: If 'fit()' has not been called yet.
            ValueError: If no columns match the deletion criteria.

        Returns:
            pl.DataFrame: The transformed DataFrame with the specified columns deleted.
        """
        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__}.")
        if self.columns_to_delete is None:
            raise ValueError("No columns to delete. `fit()` has not been called yet.")
        if not self.columns_to_delete:
            raise ValueError(
                "No columns to delete. `fit()` found no columns matching the deletion criteria."
            )
        return df.drop(self.columns_to_delete)

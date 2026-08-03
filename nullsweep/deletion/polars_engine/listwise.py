import polars as pl
from typing import Union
from ...bases.handler import AHandler


class ListWiseDeleterPolars(AHandler):
    """
    A class to delete rows from a Polars DataFrame based on the number or proportion of missing values in each row.
    """

    def __init__(self, threshold: Union[float, int] = 0.5):
        """
        Initialize the ListWiseDeleterPolars with a threshold for missing values.

        Args:
            threshold (Union[float, int], optional): The threshold for missing values to trigger row deletion. Defaults to 0.5.

        Raises:
            TypeError: If 'threshold' is not an integer or a float.
            ValueError: If 'threshold' is a float and not between 0.0 and 1.0.
            ValueError: If 'threshold' is an integer and is negative.
        """
        if not isinstance(threshold, (int, float)):
            raise TypeError("Threshold must be an integer or a float.")
        if isinstance(threshold, float) and not (0 <= threshold <= 1):
            raise ValueError("If threshold is a float, it must be between 0.0 and 1.0.")
        if isinstance(threshold, int) and threshold < 0:
            raise ValueError("If threshold is an integer, it must be non-negative.")

        self.threshold = threshold
        self.condition = None

    def fit(self, df: pl.DataFrame) -> "ListWiseDeleterPolars":
        """
        Fit the ListWiseDeleterPolars to the DataFrame to determine which rows to keep based on the threshold.

        Args:
            df (pl.DataFrame): The DataFrame to fit the ListWiseDeleterPolars to.

        Raises:
            TypeError: If 'df' is not a Polars DataFrame.
            ValueError: If 'df' has no columns.

        Returns:
            ListWiseDeleterPolars: The fitted ListWiseDeleterPolars instance.
        """
        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__}.")
        if df.width == 0:
            raise ValueError("Cannot fit on a DataFrame with no columns.")

        # Create an expression list: for each column, 1 if not null, 0 if null.
        non_null_exprs = [pl.col(c).is_not_null().cast(pl.Int8) for c in df.columns]
        # Compute the row-wise sum of non-null values.
        condition_df = df.select(
            pl.sum_horizontal(non_null_exprs).alias("non_null_count")
        )

        # For an integer threshold, keep rows with missing_count < threshold,
        # which is equivalent to non_null_count > (df.width - threshold)
        if isinstance(self.threshold, int):
            self.condition = condition_df["non_null_count"] > (
                df.width - self.threshold
            )
        # For a float threshold, keep rows with missing proportion less than threshold,
        # i.e. non_null_count/df.width > 1 - threshold.
        else:
            self.condition = (condition_df["non_null_count"] / df.width) > (
                1 - self.threshold
            )

        return self

    def transform(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Transform the DataFrame by deleting rows based on the fitted condition.

        Args:
            df (pl.DataFrame): The DataFrame to transform.

        Raises:
            TypeError: If 'df' is not a Polars DataFrame.
            ValueError: If 'fit()' has not been called yet.
            ValueError: If the number of rows in 'df' does not match the number of rows in the DataFrame used in 'fit()'.

        Returns:
            pl.DataFrame: The transformed DataFrame with rows deleted based on the fitted condition.
        """
        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__}.")
        if self.condition is None:
            raise ValueError(
                "No condition to filter rows. Please fit the handler first."
            )
        if len(df) != len(self.condition):
            raise ValueError(
                f"DataFrame passed to transform() has {len(df)} rows, but fit() was called "
                f"on a DataFrame with {len(self.condition)} rows. "
                "Pass the same DataFrame to both fit() and transform(), or call fit_transform()."
            )
        return df.filter(self.condition)

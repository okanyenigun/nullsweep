import polars as pl
from ....bases.handler import AHandler


class LinearInterpolationImputerPolars(AHandler):
    """
    A class to perform linear interpolation imputation on a specified column of a Polars DataFrame.
    """

    def __init__(self, column: str, method: str = "linear", **kwargs):
        """
        Args:
            column (str): The name of the column to impute.
            method (str, optional): The interpolation method to use. Defaults to "linear".

        Raises:
            TypeError: If 'column' is not a non-empty string.
            TypeError: If 'method' is not a string.
            ValueError: If 'method' is not "linear".
        """
        if not isinstance(column, str) or not column:
            raise TypeError("`column` must be a non-empty string.")
        if not isinstance(method, str):
            raise TypeError("`method` must be a string.")
        if method != "linear":
            raise ValueError(
                f"Polars only supports linear interpolation. Received: {method}"
            )
        self.column = column
        self.method = method
        self.is_fitted = False

    def fit(self, df: pl.DataFrame) -> "LinearInterpolationImputerPolars":
        """
        Fit the LinearInterpolationImputerPolars instance to the specified column in the Polars DataFrame.

        Args:
            df (pl.DataFrame): The Polars DataFrame containing the column to fit.

        Raises:
            TypeError: If 'df' is not a Polars DataFrame.
            ValueError: If the specified column is not found in the DataFrame.
            ValueError: If the DataFrame is empty.

        Returns:
            LinearInterpolationImputerPolars: The fitted imputer instance.
        """
        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__}.")
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")
        if df.is_empty():
            raise ValueError("Cannot fit an imputer on an empty DataFrame.")
        self.is_fitted = True
        return self

    def transform(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Impute missing values in the specified column using linear interpolation.

        Args:
            df (pl.DataFrame): The Polars DataFrame to transform.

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
            raise RuntimeError("Call 'fit' before 'transform'")
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")

        return df.with_columns(
            pl.col(self.column)
            .interpolate()
            .forward_fill()
            .backward_fill()
            .alias(self.column)
        )

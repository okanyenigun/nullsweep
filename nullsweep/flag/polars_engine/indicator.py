import polars as pl
from typing import Optional, Union, Iterable
from ...bases.handler import AHandler


class MissingIndicatorPolars(AHandler):
    """
    A class to generate a binary indicator column for missing values
    in a specified column using Polars DataFrame.
    """

    def __init__(
        self,
        column: Optional[Union[Iterable, str]] = None,
        indicator_column_suffix: str = "_missing",
        include_all_columns: bool = False,
    ):
        """
        Args:
            column (Optional[Union[Iterable, str]], optional): given column(s) to generate the indicator column for. If None, only columns with missing values are used by default.
            indicator_column_suffix (str, optional): The suffix to append to the column name to generate the indicator column name. Defaults to "_missing".
            include_all_columns (bool, optional): When column is None, generate indicators for every column instead of only columns with missing values. Defaults to False.
        """
        if not isinstance(indicator_column_suffix, str):
            raise TypeError("Indicator column suffix must be a string.")
        if not isinstance(include_all_columns, bool):
            raise TypeError("`include_all_columns` must be a boolean.")
        
        self.column = column
        self.indicator_column_suffix = indicator_column_suffix
        self.include_all_columns = include_all_columns
        self.target_columns = None
        self.indicator_column_names = None

    def fit(self, df: pl.DataFrame) -> 'MissingIndicatorPolars':
        """
        Fit the MissingIndicator to the DataFrame.

        Args:
            df (pl.DataFrame): The DataFrame to fit the MissingIndicator to.

        Returns:
            MissingIndicatorPolars: The fitted MissingIndicator.
        """
        if self.column is None:
            if self.include_all_columns:
                self.target_columns = list(df.columns)
            else:
                self.target_columns = [col for col in df.columns if df[col].null_count() > 0]
        elif isinstance(self.column, str):
            self.target_columns = [self.column]
        else:
            self.target_columns = list(self.column)

        # Check if the target column(s) are in the DataFrame
        missing_columns = [col for col in self.target_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(f"Target column(s) {missing_columns} not found in the DataFrame.")

        # Determine the name for the indicator column
        self.indicator_column_names = [
            f"{col}{self.indicator_column_suffix}" for col in self.target_columns
        ]

        collisions = [name for name in self.indicator_column_names if name in df.columns]
        if collisions:
            raise ValueError(
                f"Indicator column(s) {collisions} already exist in the DataFrame. "
                "Use a different `indicator_column_suffix` or rename existing columns."
            )

        return self

    def transform(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Transform the DataFrame by adding indicator columns for missing values.
        
        Args:
            df (pl.DataFrame): The DataFrame to transform.
            
        Returns:
            pl.DataFrame: The transformed DataFrame with indicator columns.
        """
        if self.indicator_column_names is None:
            raise ValueError("The MissingIndicator has not been fitted yet. Call 'fit' first.")

        collisions = [name for name in self.indicator_column_names if name in df.columns]
        if collisions:
            raise ValueError(
                f"Indicator column(s) {collisions} already exist in the DataFrame. "
                "Use a different `indicator_column_suffix` or rename existing columns."
            )

        # Create expressions for all indicator columns
        expressions = []
        for col, indicator_name in zip(self.target_columns, self.indicator_column_names):
            expressions.append(
                pl.col(col).is_null().cast(pl.Int64).alias(indicator_name)
            )
        
        # Add all indicator columns at once
        return df.with_columns(expressions)

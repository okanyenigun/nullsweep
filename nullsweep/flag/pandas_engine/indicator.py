import pandas as pd
from typing import Optional, Union, Iterable
from ...bases.handler import AHandler


class MissingIndicatorPandas(AHandler):
    """
    A class to generate a binary indicator column for missing values
    in a specified column.
    """

    def __init__(
        self,
        column: Optional[Union[Iterable, str]] = None,
        indicator_column_suffix: str = "_missing",
        include_all_columns: bool = False,
    ):
        """
        Initialize the MissingIndicatorPandas instance.

        Args:
            column (Optional[Union[Iterable, str]], optional): The column(s) to generate the indicator for. Defaults to None.
            indicator_column_suffix (str, optional): The suffix to append to the column name for the indicator column. Defaults to "_missing".
            include_all_columns (bool, optional): Whether to include all columns when column is None. Defaults to False.

        Raises:
            TypeError: If 'indicator_column_suffix' is not a string.
            ValueError: If 'indicator_column_suffix' is an empty string.
            TypeError: If 'include_all_columns' is not a boolean.
            ValueError: If 'column' is an empty list.
            TypeError: If elements of 'column' are not strings.
        """
        if not isinstance(indicator_column_suffix, str):
            raise TypeError("Indicator column suffix must be a string.")
        if not indicator_column_suffix:
            raise ValueError("'indicator_column_suffix' must not be an empty string.")
        if not isinstance(include_all_columns, bool):
            raise TypeError("`include_all_columns` must be a boolean.")
        if column is not None and not isinstance(column, str):
            if isinstance(column, list):
                if len(column) == 0:
                    raise ValueError("'column' must not be an empty list.")
                if not all(isinstance(c, str) for c in column):
                    raise TypeError("All elements of 'column' must be strings.")

        self.column = column
        self.indicator_column_suffix = indicator_column_suffix
        self.include_all_columns = include_all_columns
        self.target_columns = None
        self.indicator_column_names = None

    def fit(self, df: pd.DataFrame) -> "MissingIndicatorPandas":
        """
        Fit the MissingIndicator to the DataFrame.

        Args:
            df (pd.DataFrame): The DataFrame to fit the MissingIndicator to.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If 'column' is specified but not found in the DataFrame.
            ValueError: If 'column' is an empty list.
            ValueError: If indicator column names collide with existing columns.

        Returns:
            MissingIndicatorPandas: The fitted MissingIndicator.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")

        if self.column is None:
            if self.include_all_columns:
                self.target_columns = df.columns.tolist()
            else:
                self.target_columns = df.columns[df.isnull().any()].tolist()
        elif isinstance(self.column, str):
            self.target_columns = [self.column]
        else:
            self.target_columns = list(self.column)
            if len(self.target_columns) == 0:
                raise ValueError("'column' iterable must not be empty.")

        # Check if the target column(s) are in the DataFrame
        missing_columns = [col for col in self.target_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(
                f"Target column(s) {missing_columns} not found in the DataFrame."
            )

        # Determine the name for the indicator column
        self.indicator_column_names = [
            f"{col}{self.indicator_column_suffix}" for col in self.target_columns
        ]

        collisions = [
            name for name in self.indicator_column_names if name in df.columns
        ]
        if collisions:
            raise ValueError(
                f"Indicator column(s) {collisions} already exist in the DataFrame. "
                "Use a different `indicator_column_suffix` or rename existing columns."
            )

        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the DataFrame by adding indicator columns for missing values.

        Args:
            df (pd.DataFrame): The DataFrame to transform.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If the MissingIndicator has not been fitted yet.
            ValueError: If indicator column names collide with existing columns.

        Returns:
            pd.DataFrame: The transformed DataFrame with indicator columns added.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        if self.indicator_column_names is None:
            raise ValueError(
                "The MissingIndicator has not been fitted yet. Call 'fit' first."
            )

        collisions = [
            name for name in self.indicator_column_names if name in df.columns
        ]
        if collisions:
            raise ValueError(
                f"Indicator column(s) {collisions} already exist in the DataFrame. "
                "Use a different `indicator_column_suffix` or rename existing columns."
            )

        result = df.copy()
        for col, indicator_name in zip(
            self.target_columns, self.indicator_column_names
        ):
            result[indicator_name] = result[col].isnull().astype(int)

        return result

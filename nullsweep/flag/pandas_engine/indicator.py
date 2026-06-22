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

    def fit(self, df: pd.DataFrame) -> 'MissingIndicatorPandas':
        if self.column is None:
            if self.include_all_columns:
                self.target_columns = df.columns.tolist()
            else:
                self.target_columns = df.columns[df.isnull().any()].tolist()
        elif isinstance(self.column, str):
            self.target_columns = [self.column]
        else:
            self.target_columns = list(self.column) 
        
        # Check if the target column(s) are in the DataFrame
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

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.indicator_column_names is None:
            raise ValueError("The MissingIndicator has not been fitted yet. Call 'fit' first.")

        collisions = [name for name in self.indicator_column_names if name in df.columns]
        if collisions:
            raise ValueError(
                f"Indicator column(s) {collisions} already exist in the DataFrame. "
                "Use a different `indicator_column_suffix` or rename existing columns."
            )

        df = df.copy()
        for col, indicator_name in zip(self.target_columns, self.indicator_column_names):
            df[indicator_name] = df[col].isnull().astype(int)
            
        return df

import pandas as pd
from typing import Union, Optional, List
from ...bases.handler import AHandler


class ListWiseDeleterPandas(AHandler):
    """
    A class to delete rows from a DataFrame based on the number of missing values in each row.
    """

    def __init__(
        self,
        threshold: Union[float, int] = 0.5,
        column: Optional[Union[str, List[str]]] = None,
    ):
        """
        Args:
            threshold (Union[float, int], optional): The threshold for missing values. Defaults to 0.5.
            column (Optional[Union[str, List[str]]], optional): The column(s) to check for missing values. Defaults to None.
        """
        if not isinstance(threshold, (int, float)):
            raise TypeError("Threshold must be an integer or a float.")

        if isinstance(threshold, float) and not (0 <= threshold <= 1):
            raise ValueError("If threshold is a float, it must be between 0.0 and 1.0.")

        if isinstance(threshold, int) and threshold < 0:
            raise ValueError("If threshold is an integer, it must be non-negative.")

        if column is not None:
            if isinstance(column, list):
                if len(column) == 0:
                    raise ValueError("'column' must not be an empty list.")
                if not all(isinstance(c, str) for c in column):
                    raise TypeError("All elements of 'column' must be strings.")
            elif not isinstance(column, str):
                raise TypeError("'column' must be a string or a list of strings.")

        self.threshold = threshold
        self.column = column
        self.condition = None
        self.columns_to_check = None

    def fit(self, df: pd.DataFrame) -> "ListWiseDeleterPandas":
        """
        Fit the ListWiseDeleterPandas to the DataFrame.

        Args:
            df (pd.DataFrame): The DataFrame to fit the ListWiseDeleterPandas to.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If 'df' has no columns.
            ValueError: If any of the specified columns are not in the DataFrame.

        Returns:
            ListWiseDeleterPandas: The fitted ListWiseDeleterPandas instance.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")

        if self.column is None:
            self.columns_to_check = df.columns.tolist()
            if len(self.columns_to_check) == 0:
                raise ValueError("Cannot fit on a DataFrame with no columns.")
        else:
            if isinstance(self.column, str):
                self.columns_to_check = [self.column]
            else:
                self.columns_to_check = list(self.column)

            missing_cols = [
                col for col in self.columns_to_check if col not in df.columns
            ]
            if missing_cols:
                raise ValueError(f"Columns {missing_cols} not found in DataFrame")

        df_subset = df[self.columns_to_check]

        if isinstance(self.threshold, int):
            self.condition = df_subset.isnull().sum(axis=1) < self.threshold
        else:
            self.condition = (
                df_subset.isnull().sum(axis=1) / len(self.columns_to_check)
            ) < self.threshold

        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the DataFrame by deleting rows based on the fitted condition.

        Args:
            df (pd.DataFrame): The DataFrame to transform.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If 'fit()' has not been called yet.
            ValueError: If the number of rows in 'df' does not match the number of rows in the DataFrame used in 'fit()'.

        Returns:
            pd.DataFrame: The transformed DataFrame with rows deleted based on the fitted condition.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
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

        return df[self.condition]

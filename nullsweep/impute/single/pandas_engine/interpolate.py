import pandas as pd
from ....bases.handler import AHandler


class LinearInterpolationImputerPandas(AHandler):
    """
    A class that applies linear interpolation to impute missing values in a pandas Series.
    Mimics the behavior of scikit-learn transformers with fit, fit_transform, and transform methods.
    """

    def __init__(self, column: str, method: str = "linear", **kwargs):
        """
        Args:
            column (str): The name of the column to impute.
            method (str, optional): The interpolation method to use. Defaults to "linear".

        Raises:
            TypeError: If 'column' is not a non-empty string.
            TypeError: If 'method' is not a string.
        """
        if not isinstance(column, str) or not column:
            raise TypeError("`column` must be a non-empty string.")
        if not isinstance(method, str):
            raise TypeError("`method` must be a string.")
        self.column = column
        self.method = method
        self.is_fitted = False

    def fit(self, df: pd.DataFrame) -> "LinearInterpolationImputerPandas":
        """
        Fit the LinearInterpolationImputerPandas to the DataFrame.

        Args:
            df (pd.DataFrame): The DataFrame to fit the LinearInterpolationImputerPandas to.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If the specified column is not found in the DataFrame.
            ValueError: If 'df' is empty.

        Returns:
            LinearInterpolationImputerPandas: The fitted LinearInterpolationImputerPandas instance.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")
        if df.empty:
            raise ValueError("Cannot fit an imputer on an empty DataFrame.")

        self.is_fitted = True
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the DataFrame by applying linear interpolation to the specified column.

        Args:
            df (pd.DataFrame): The DataFrame to transform.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            RuntimeError: If the imputer has not been fitted yet.
            ValueError: If the specified column is not found in the DataFrame.

        Returns:
            pd.DataFrame: The transformed DataFrame with missing values imputed.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        if not self.is_fitted:
            raise RuntimeError(
                "This LinearInterpolationImputer instance is not fitted yet. "
                "Call 'fit' before calling 'transform'."
            )
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")
        result = df.copy()
        result[self.column] = result[self.column].interpolate(
            method=self.method, limit_direction="both"
        )
        return result

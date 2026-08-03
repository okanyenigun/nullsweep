import pandas as pd
from ....bases.handler import AHandler


class DirectionFillImputer(AHandler):
    """
    A class that wraps forward fill and backward fill for imputing missing values in a pandas Series.
    Mimics the behavior of scikit-learn transformers with fit, fit_transform, and transform methods.
    The strategy can be set to 'forward' or 'backward' to determine the fill direction.
    """

    def __init__(self, column: str, strategy="forwardfill"):
        """
        Args:
            column (str): The name of the column to impute.
            strategy (str, optional): The fill strategy, either "forwardfill" or "backfill". Defaults to "forwardfill".

        Raises:
            TypeError: If 'strategy' is not a string or 'column' is not a non-empty string.
            ValueError: If 'strategy' is not "forwardfill" or "backfill".
        """
        if not isinstance(strategy, str):
            raise TypeError("`strategy` must be a string.")
        if strategy not in ["forwardfill", "backfill"]:
            raise ValueError("Strategy must be either 'forwardfill' or 'backfill'.")
        if not isinstance(column, str) or not column:
            raise TypeError(
                "`column` must be a non-empty string representing the column name."
            )

        self.column = column
        self.strategy = strategy
        self.is_fitted = False

    def fit(self, df: pd.DataFrame) -> "DirectionFillImputer":
        """
        Fit the DirectionFillImputer to the DataFrame.

        Args:
            df (pd.DataFrame): The DataFrame to fit the DirectionFillImputer to.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If the specified column is not found in the DataFrame.

        Returns:
            DirectionFillImputer: The fitted DirectionFillImputer instance.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")
        self.is_fitted = True
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the DataFrame by imputing missing values in the specified column using the chosen fill strategy.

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
                "This FillImputer instance is not fitted yet. "
                "Call 'fit' before calling 'transform'."
            )
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")

        result = df.copy()
        if self.strategy == "forwardfill":
            result[self.column] = result[self.column].ffill()
        elif self.strategy == "backfill":
            result[self.column] = result[self.column].bfill()
        return result

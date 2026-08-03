import pandas as pd
from sklearn.impute import KNNImputer
from typing import Optional, Union, Iterable
from .....bases.handler import AHandler
from .....utils.decorators import to_pandas


class KNNImputerWrapper(AHandler):
    """
    A wrapper for sklearn's KNNImputer to handle missing values in DataFrames.
    """

    def __init__(
        self, column: Optional[Union[Iterable, str]] = None, n_neighbors: int = 5
    ):
        """
        Initialize the KNNImputerWrapper instance.

        Args:
            column (Optional[Union[Iterable, str]], optional): The column(s) to impute. Defaults to None.
            n_neighbors (int, optional): The number of neighbors to use for KNN imputation. Defaults to 5.

        Raises:
            TypeError: If 'n_neighbors' is not an integer.
            ValueError: If 'n_neighbors' is not a positive integer.
            ValueError: If 'column' is an empty list.
            TypeError: If elements of 'column' are not strings.
        """
        if isinstance(n_neighbors, bool):
            raise TypeError("`n_neighbors` must be an integer, not bool.")
        if not isinstance(n_neighbors, int) or n_neighbors <= 0:
            raise ValueError("`n_neighbors` must be a positive integer.")
        if column is not None and not isinstance(column, str):
            if isinstance(column, list):
                if len(column) == 0:
                    raise ValueError("'column' must not be an empty list.")
                if not all(isinstance(c, str) for c in column):
                    raise TypeError("All elements of 'column' must be strings.")
        self.column = column
        self.n_neighbors = n_neighbors
        self.imputer = None
        self.target_columns = None
        self.feature_columns = None

    def _resolve_target_columns(self, df: pd.DataFrame) -> list:
        """
        Resolve the target columns for KNN imputation.

        Args:
            df (pd.DataFrame): The DataFrame to resolve target columns from.

        Returns:
            list: The list of target columns for KNN imputation.
        """
        if self.column is None:
            return df.columns[df.isnull().any()].tolist()
        if isinstance(self.column, str):
            return [self.column]
        return list(self.column)

    def _resolve_feature_columns(self, df: pd.DataFrame) -> list:
        """
        Resolve the feature columns for KNN imputation. Only numeric columns are considered.

        Args:
            df (pd.DataFrame): The DataFrame to resolve feature columns from.

        Returns:
            list: The list of numeric feature columns for KNN imputation.
        """
        return [
            column for column in df.columns if pd.api.types.is_numeric_dtype(df[column])
        ]

    def _validate_fit_columns(self, df: pd.DataFrame) -> None:
        """
        Validate the target and feature columns for KNN imputation.

        Args:
            df (pd.DataFrame): The DataFrame to validate columns from.

        Raises:
            ValueError: If any target column is not found in the DataFrame.
            ValueError: If no missing values are found in the target columns.
            ValueError: If any target column is non-numeric.
            ValueError: If there are fewer than two numeric feature columns.
        """
        self.target_columns = self._resolve_target_columns(df)

        missing_columns = [col for col in self.target_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(
                f"Target column(s) {missing_columns} not found in the DataFrame."
            )

        if not self.target_columns or not any(df[self.target_columns].isnull().any()):
            raise ValueError("No missing values found in the specified target columns.")

        non_numeric_targets = [
            col
            for col in self.target_columns
            if not pd.api.types.is_numeric_dtype(df[col])
        ]
        if non_numeric_targets:
            raise ValueError(
                "KNN imputation supports numeric target columns only. "
                f"Encode or use a categorical strategy for {non_numeric_targets}."
            )

        self.feature_columns = self._resolve_feature_columns(df)
        if len(self.feature_columns) < 2:
            raise ValueError(
                "KNN imputation requires at least two numeric columns so target "
                "values can be inferred from other features."
            )

    def _validate_transform_columns(self, df: pd.DataFrame) -> None:
        """
        Validate the feature columns for KNN imputation during transformation.

        Args:
            df (pd.DataFrame): The DataFrame to validate feature columns from.

        Raises:
            ValueError: If any feature column is not found in the DataFrame.
            ValueError: If any feature column is non-numeric.
        """
        missing_features = [
            col for col in self.feature_columns if col not in df.columns
        ]
        if missing_features:
            raise ValueError(
                f"Feature column(s) {missing_features} not found in the DataFrame."
            )

        non_numeric_features = [
            col
            for col in self.feature_columns
            if not pd.api.types.is_numeric_dtype(df[col])
        ]
        if non_numeric_features:
            raise ValueError(
                "KNN imputation feature columns must remain numeric. "
                f"Non-numeric feature column(s): {non_numeric_features}."
            )

    @to_pandas
    def fit(self, df: pd.DataFrame) -> "KNNImputerWrapper":
        """
        Fit the KNN imputer on the specified DataFrame.

        Args:
            df (pd.DataFrame): The DataFrame to fit the KNN imputer on.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.

        Returns:
            KNNImputerWrapper: The fitted KNN imputer wrapper.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        self._validate_fit_columns(df)

        self.imputer = KNNImputer(n_neighbors=self.n_neighbors)
        self.imputer.fit(df[self.feature_columns])

        return self

    @to_pandas
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the DataFrame by imputing missing values using the fitted KNN imputer.

        Args:
            df (pd.DataFrame): The DataFrame to transform using the fitted KNN imputer.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If the imputer has not been fitted yet.

        Returns:
            pd.DataFrame: The transformed DataFrame with imputed values.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        if self.imputer is None:
            raise ValueError("The imputer has not been fitted yet. Call 'fit' first.")

        # Copy the DataFrame to ensure immutability
        df_copy = df.copy()
        self._validate_transform_columns(df_copy)

        imputed_values = self.imputer.transform(df_copy[self.feature_columns])
        imputed_df = pd.DataFrame(
            imputed_values, columns=self.feature_columns, index=df_copy.index
        )

        df_copy[self.target_columns] = imputed_df[self.target_columns]

        return df_copy

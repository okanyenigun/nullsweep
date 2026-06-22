import pandas as pd
from sklearn.experimental import enable_iterative_imputer  # noqa
from sklearn.impute import IterativeImputer
from typing import Optional, Union, Iterable, Any
from .....bases.handler import AHandler
from .....utils.decorators import to_pandas


class MICEImputer(AHandler):
    """
    A wrapper for sklearn's IterativeImputer to handle multivariate imputation
    for missing values in DataFrames.
    """

    def __init__(
        self,
        column: Optional[Union[Iterable, str]] = None,
        estimator: Optional[Any] = None,
        max_iter: int = 10,
        random_state: Optional[Any] = None,
    ):
        """
        Args:
            column (Optional[Union[Iterable, str]], optional): . Defaults to None.
            estimator (Optional[Any], optional): Estimator to use for imputation. Defaults to None.
            max_iter (int, optional): Maximum number of imputation rounds. Defaults to 10.
            random_state (Optional[Any], optional): Random state for reproducibility. Defaults to None.
        """
        if not isinstance(max_iter, int) or max_iter <= 0:
            raise ValueError("`max_iter` must be a positive integer.")
        self.column = column
        self.estimator = estimator
        self.max_iter = max_iter
        self.random_state = random_state
        self.imputer = None
        self.target_columns = None
        self.feature_columns = None

    def _resolve_target_columns(self, df: pd.DataFrame) -> list:
        if self.column is None:
            return df.columns[df.isnull().any()].tolist()
        if isinstance(self.column, str):
            return [self.column]
        return list(self.column)

    def _resolve_feature_columns(self, df: pd.DataFrame) -> list:
        return [
            column
            for column in df.columns
            if pd.api.types.is_numeric_dtype(df[column])
        ]

    def _validate_fit_columns(self, df: pd.DataFrame) -> None:
        self.target_columns = self._resolve_target_columns(df)

        missing_columns = [col for col in self.target_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(f"Target column(s) {missing_columns} not found in the DataFrame.")

        if not self.target_columns or not any(df[self.target_columns].isnull().any()):
            raise ValueError("No missing values found in the specified target columns.")

        non_numeric_targets = [
            col
            for col in self.target_columns
            if not pd.api.types.is_numeric_dtype(df[col])
        ]
        if non_numeric_targets:
            raise ValueError(
                "MICE imputation supports numeric target columns only. "
                f"Encode or use a categorical strategy for {non_numeric_targets}."
            )

        self.feature_columns = self._resolve_feature_columns(df)
        if len(self.feature_columns) < 2:
            raise ValueError(
                "MICE imputation requires at least two numeric columns so target "
                "values can be inferred from other features."
            )

    def _validate_transform_columns(self, df: pd.DataFrame) -> None:
        missing_features = [col for col in self.feature_columns if col not in df.columns]
        if missing_features:
            raise ValueError(f"Feature column(s) {missing_features} not found in the DataFrame.")

        non_numeric_features = [
            col
            for col in self.feature_columns
            if not pd.api.types.is_numeric_dtype(df[col])
        ]
        if non_numeric_features:
            raise ValueError(
                "MICE imputation feature columns must remain numeric. "
                f"Non-numeric feature column(s): {non_numeric_features}."
            )

    @to_pandas
    def fit(self, df: pd.DataFrame) -> 'MICEImputer':
        self._validate_fit_columns(df)

        self.imputer = IterativeImputer(
            estimator=self.estimator,
            max_iter=self.max_iter,
            random_state=self.random_state,
        )

        self.imputer.fit(df[self.feature_columns])

        return self

    @to_pandas
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.imputer is None:
            raise ValueError("The imputer has not been fitted yet. Call 'fit' first.")

        # Copy the DataFrame to ensure immutability
        df_copy = df.copy()
        self._validate_transform_columns(df_copy)

        imputed_array = self.imputer.transform(df_copy[self.feature_columns])

        imputed_df = pd.DataFrame(
            imputed_array,
            columns=self.feature_columns,
            index=df_copy.index
        )

        df_copy[self.target_columns] = imputed_df[self.target_columns]
        return df_copy

import pandas as pd
from sklearn.base import clone
from sklearn.linear_model import LinearRegression
from typing import Optional, Union, Iterable, Any
from .....bases.handler import AHandler
from .....utils.decorators import to_pandas


class RegressionImputer(AHandler):
    """
    Impute missing values using regression models for specified columns.
    """

    def __init__(
        self,
        column: Optional[Union[str, Iterable[str]]] = None,
        estimator: Optional[Any] = None,
        predictor_strategy: str = "mean",
    ):
        """
        Args:
            column (Optional[Union[str, Iterable[str]]], optional): Defaults to None.
            estimator (Optional[Any], optional): Estimator to use for imputation. Defaults to None.
            predictor_strategy (str, optional): Strategy to use for imputing missing predictors. Defaults to "mean". Can be one of "mean", "median", or "most_frequent".
        """
        if not isinstance(predictor_strategy, str):
            raise TypeError("`predictor_strategy` must be a string.")
        if predictor_strategy not in {"mean", "median", "most_frequent"}:
            raise ValueError(
                "`predictor_strategy` must be one of 'mean', 'median', or 'most_frequent'."
            )
        if column is not None and not isinstance(column, str):
            if isinstance(column, list):
                if len(column) == 0:
                    raise ValueError("'column' must not be an empty list.")
                if not all(isinstance(c, str) for c in column):
                    raise TypeError("All elements of 'column' must be strings.")

        self.column = column
        self.estimator = estimator if estimator is not None else LinearRegression()
        self.estimators = {}
        self.target_columns = None
        self.predictor_strategy = predictor_strategy

    def _resolve_target_columns(self, df: pd.DataFrame) -> list:
        """
        Resolve the target columns for regression imputation.

        Args:
            df (pd.DataFrame): The DataFrame to resolve target columns from.

        Returns:
            list: The list of target columns for regression imputation.
        """
        if self.column is None:
            return df.columns[df.isnull().any()].tolist()
        if isinstance(self.column, str):
            return [self.column]
        return list(self.column)

    def _validate_target_column(self, df: pd.DataFrame, column: str) -> None:
        """
        Validate the target column for regression imputation.

        Args:
            df (pd.DataFrame): The DataFrame containing the target column.
            column (str): The target column to validate.

        Raises:
            ValueError: If the target column is not found in the DataFrame.
            ValueError: If the target column is not numeric.
        """
        if column not in df.columns:
            raise ValueError(f"Target column '{column}' not found in the DataFrame.")

        if not pd.api.types.is_numeric_dtype(df[column]):
            raise ValueError(
                "Regression imputation supports numeric target columns only. "
                f"Encode or use a categorical strategy for '{column}'."
            )

    def _validate_training_data(
        self, df: pd.DataFrame, column: str, numeric_predictors: list
    ) -> pd.DataFrame:
        """
        Validate the training data for regression imputation.

        Args:
            df (pd.DataFrame): The DataFrame containing the training data.
            column (str): The target column for regression imputation.
            numeric_predictors (list): The list of numeric predictor columns for the target column.

        Raises:
            ValueError: If the target column has no observed values to train the regression imputer.
            ValueError: If no numeric predictors are available for the target column.

        Returns:
            pd.DataFrame: The non-missing training data for the target column.
        """
        missing_mask = df[column].isnull()
        non_missing_data = df.loc[~missing_mask]

        if non_missing_data.empty:
            raise ValueError(
                f"Target column '{column}' has no observed values to train "
                "a regression imputer."
            )

        if len(numeric_predictors) == 0:
            raise ValueError(
                f"No numeric predictors available for column '{column}'. "
                "Regression imputation requires at least one numeric predictor column."
            )

        return non_missing_data

    @to_pandas
    def fit(self, df: pd.DataFrame) -> "RegressionImputer":
        """
        Fit the RegressionImputer to the DataFrame.

        Args:
            df (pd.DataFrame): The DataFrame to fit the RegressionImputer to.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.

        Returns:
            RegressionImputer: The fitted RegressionImputer instance.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        self.target_columns = self._resolve_target_columns(df)

        for col in self.target_columns:
            self._validate_target_column(df, col)
            all_predictors = df.columns.drop(col)
            numeric_predictors = [
                p for p in all_predictors if pd.api.types.is_numeric_dtype(df[p])
            ]
            non_missing_data = self._validate_training_data(df, col, numeric_predictors)

            X_train = self._fill_missing_predictors(
                non_missing_data[numeric_predictors]
            )
            y_train = non_missing_data[col]

            estimator_clone = clone(self.estimator)
            estimator_clone.fit(X_train, y_train)

            self.estimators[col] = (estimator_clone, numeric_predictors)

        return self

    def _fill_missing_predictors(self, df: pd.DataFrame) -> pd.DataFrame:
        """Fill missing values in predictors based on the selected strategy."""
        result_df = df.copy()

        for col in df.columns:
            if df[col].isnull().any():
                non_missing = df[col].dropna()
                if non_missing.empty:
                    raise ValueError(
                        f"Predictor column '{col}' has no observed values to fill "
                        "before regression imputation."
                    )

                col_dtype = df[col].dtype

                if self.predictor_strategy == "mean":
                    if pd.api.types.is_numeric_dtype(col_dtype):
                        fill_value = df[col].mean()
                    else:
                        fill_value = (
                            df[col].mode().iloc[0]
                            if not df[col].mode().empty
                            else df[col].dropna().iloc[0]
                        )
                elif self.predictor_strategy == "median":
                    if pd.api.types.is_numeric_dtype(col_dtype):
                        fill_value = df[col].median()
                    else:
                        fill_value = (
                            df[col].mode().iloc[0]
                            if not df[col].mode().empty
                            else df[col].dropna().iloc[0]
                        )
                elif self.predictor_strategy == "most_frequent":
                    fill_value = (
                        df[col].mode().iloc[0]
                        if not df[col].mode().empty
                        else df[col].dropna().iloc[0]
                    )
                else:
                    raise ValueError(
                        f"Unknown predictor strategy: {self.predictor_strategy}"
                    )

                result_df[col] = result_df[col].fillna(fill_value)

        return result_df

    @to_pandas
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Transform the DataFrame by imputing missing values using the fitted regression models.

        Args:
            df (pd.DataFrame): The DataFrame to transform using the fitted regression models.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If the imputer has not been fitted yet.
            ValueError: If any predictor column is missing in the DataFrame.
            ValueError: If any predictor column is non-numeric.

        Returns:
            pd.DataFrame: The transformed DataFrame with imputed values.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        if not self.estimators:
            raise ValueError("The imputer has not been fitted yet. Call 'fit' first.")

        df_copy = df.copy()

        for col, (estimator, numeric_predictors) in self.estimators.items():
            self._validate_target_column(df_copy, col)

            missing_predictors = [
                p for p in numeric_predictors if p not in df_copy.columns
            ]
            if missing_predictors:
                raise ValueError(
                    f"Predictor column(s) {missing_predictors} not found in the DataFrame."
                )

            non_numeric_predictors = [
                p
                for p in numeric_predictors
                if not pd.api.types.is_numeric_dtype(df_copy[p])
            ]
            if non_numeric_predictors:
                raise ValueError(
                    "Regression imputation predictor columns must remain numeric. "
                    f"Non-numeric predictor column(s): {non_numeric_predictors}."
                )

            missing_mask = df_copy[col].isnull()

            if missing_mask.any():
                missing_data = df_copy.loc[missing_mask]

                X_missing = self._fill_missing_predictors(
                    missing_data[numeric_predictors]
                )

                predicted_values = estimator.predict(X_missing)

                df_copy.loc[missing_mask, col] = predicted_values

        return df_copy

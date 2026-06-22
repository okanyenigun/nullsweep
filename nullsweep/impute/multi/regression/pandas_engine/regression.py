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
            estimator: Optional[Any]=None,
            predictor_strategy: str="mean"
            ):
        """
        Args:
            column (Optional[Union[str, Iterable[str]]], optional): Defaults to None.
            estimator (Optional[Any], optional): Estimator to use for imputation. Defaults to None.
            predictor_strategy (str, optional): Strategy to use for imputing missing predictors. Defaults to "mean". Can be one of "mean", "median", or "most_frequent".
        """
        if predictor_strategy not in {"mean", "median", "most_frequent"}:
            raise ValueError("`predictor_strategy` must be one of 'mean', 'median', or 'most_frequent'.")
        
        self.column = column
        self.estimator = estimator if estimator is not None else LinearRegression()
        self.estimators = {}
        self.target_columns = None
        self.predictor_strategy = predictor_strategy

    def _resolve_target_columns(self, df: pd.DataFrame) -> list:
        if self.column is None:
            return df.columns[df.isnull().any()].tolist()
        if isinstance(self.column, str):
            return [self.column]
        return list(self.column)

    def _validate_target_column(self, df: pd.DataFrame, column: str) -> None:
        if column not in df.columns:
            raise ValueError(f"Target column '{column}' not found in the DataFrame.")

        if not pd.api.types.is_numeric_dtype(df[column]):
            raise ValueError(
                "Regression imputation supports numeric target columns only. "
                f"Encode or use a categorical strategy for '{column}'."
            )

    def _validate_training_data(
        self,
        df: pd.DataFrame,
        column: str,
        numeric_predictors: list
    ) -> pd.DataFrame:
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
    def fit(self, df):
        self.target_columns = self._resolve_target_columns(df)

        for col in self.target_columns:
            self._validate_target_column(df, col)
            all_predictors = df.columns.drop(col)
            numeric_predictors = [p for p in all_predictors if pd.api.types.is_numeric_dtype(df[p])]
            non_missing_data = self._validate_training_data(df, col, numeric_predictors)

            X_train = self._fill_missing_predictors(non_missing_data[numeric_predictors])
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
                        fill_value = df[col].mode().iloc[0] if not df[col].mode().empty else df[col].dropna().iloc[0]
                elif self.predictor_strategy == "median":
                    if pd.api.types.is_numeric_dtype(col_dtype):
                        fill_value = df[col].median()
                    else:
                        fill_value = df[col].mode().iloc[0] if not df[col].mode().empty else df[col].dropna().iloc[0]
                elif self.predictor_strategy == "most_frequent":
                    fill_value = df[col].mode().iloc[0] if not df[col].mode().empty else df[col].dropna().iloc[0]
                else:
                    raise ValueError(f"Unknown predictor strategy: {self.predictor_strategy}")
                
                result_df[col] = result_df[col].fillna(fill_value)
        
        return result_df
    
    @to_pandas
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if not self.estimators:
            raise ValueError("The imputer has not been fitted yet. Call 'fit' first.")

        df_copy = df.copy()
        
        for col, (estimator, numeric_predictors) in self.estimators.items():
            self._validate_target_column(df_copy, col)

            missing_predictors = [p for p in numeric_predictors if p not in df_copy.columns]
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

                X_missing = self._fill_missing_predictors(missing_data[numeric_predictors])

                predicted_values = estimator.predict(X_missing)

                df_copy.loc[missing_mask, col] = predicted_values

        return df_copy
    

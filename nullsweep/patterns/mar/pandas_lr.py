import pandas as pd
from typing import Dict, List, Tuple
from .base import MarTypeLogisticDetector


class MarLRPandas(MarTypeLogisticDetector):
    """
    A class to detect MAR patterns using logistic regression for pandas DataFrames.
    """

    def __init__(self, df, feature: str, **kwargs):
        """
        Args:
            df (pd.DataFrame): The pandas DataFrame to analyze.
            feature (str): The feature/column name to check for MAR patterns.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
            ValueError: If 'feature' is not found in the DataFrame.
        """
        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        super().__init__(df, feature, **kwargs)
        if self.feature not in df.columns:
            raise ValueError(f"Feature '{self.feature}' not found in the DataFrame.")

    def detect_pattern(self) -> Tuple[bool, Dict[str, bool]]:
        """
        Detects MAR patterns in the DataFrame using logistic regression.

        Raises:
            TypeError: If 'self.df' is not a pandas DataFrame.
            ValueError: If 'self.feature' is not found in the DataFrame.

        Returns:
            Tuple[bool, Dict[str, bool]]: A tuple containing a boolean indicating
                whether any MAR evidence is detected and a dictionary with
                candidate features and their evidence status.
        """
        if not isinstance(self.df, pd.DataFrame):
            raise TypeError(
                f"Expected a pandas DataFrame, got {type(self.df).__name__}."
            )
        if self.feature not in self.df.columns:
            raise ValueError(f"Feature '{self.feature}' not found in the DataFrame.")
        missing_encoded_values = self.df[self.feature].isna().astype(int)

        numeric_candidates = [
            col
            for col in self.df.columns
            if col != self.feature and pd.api.types.is_numeric_dtype(self.df[col])
        ]
        categorical_candidates = []
        if self.include_categorical:
            categorical_candidates = [
                col
                for col in self.df.columns
                if col != self.feature
                and not pd.api.types.is_numeric_dtype(self.df[col])
            ]

        if self.multivariate:
            return self._detect_multivariate(
                missing_encoded_values, numeric_candidates, categorical_candidates
            )

        self._set_candidate_test_count(
            len(numeric_candidates) + len(categorical_candidates)
        )

        for candidate in numeric_candidates:
            try:
                self._check_candidate(missing_encoded_values, candidate)
            except Exception:
                self._mappings[candidate] = False

        for candidate in categorical_candidates:
            try:
                self._check_categorical_candidate(missing_encoded_values, candidate)
            except Exception:
                self._mappings[candidate] = False

        return self._mar, self._mappings

    def _check_candidate(
        self, missing_encoded_values: pd.Series, candidate: str
    ) -> None:
        """
        Check if a numeric candidate feature provides MAR evidence.

        Args:
            missing_encoded_values (pd.Series): A series indicating missing values in the target feature.
            candidate (str): The candidate feature to check.

        Raises:
            ValueError: If the candidate feature contains no valid numeric values.
        """
        cleaned_target_values, df_candidate = self._clean_data(
            missing_encoded_values, candidate
        )

        if cleaned_target_values.empty or df_candidate.empty:
            raise ValueError(
                f"The candidate feature '{candidate}' contains no valid numeric values."
                f"Ensure the candidate feature has numeric values and no missing data."
            )

        if cleaned_target_values.nunique(dropna=True) < 2:
            self._mappings[candidate] = False
            return

        model_result = self._fit_logistic(cleaned_target_values, df_candidate)

        self._mappings[candidate] = bool(self._evaluate_mar(model_result, candidate))

        if self._mappings[candidate]:
            self._mar = True

        return

    def _check_categorical_candidate(
        self, missing_encoded_values: pd.Series, candidate: str
    ) -> None:
        """
        Screen a categorical candidate by one-hot encoding it (dropping the first
        level as the reference) and fitting a logistic regression of the
        missingness indicator on the resulting dummy columns.
        """
        mask = self.df[candidate].notna()
        cleaned_target_values = missing_encoded_values.loc[mask].reset_index(drop=True)
        cleaned_candidate = self.df.loc[mask, candidate].reset_index(drop=True)

        if cleaned_target_values.empty or cleaned_candidate.empty:
            raise ValueError(
                f"The candidate feature '{candidate}' contains no valid values. "
                "Ensure the candidate feature has observed values."
            )

        if (
            cleaned_target_values.nunique(dropna=True) < 2
            or cleaned_candidate.nunique(dropna=True) < 2
        ):
            self._mappings[candidate] = False
            return

        dummies = pd.get_dummies(
            cleaned_candidate, prefix=candidate, drop_first=True, dtype=float
        )
        if dummies.shape[1] == 0:
            self._mappings[candidate] = False
            return

        design = dummies.copy()
        design["new_column"] = 1.0  # intercept

        model_result = self._fit_logistic(cleaned_target_values, design)

        self._mappings[candidate] = bool(
            self._evaluate_mar_group(model_result, list(dummies.columns))
        )

        if self._mappings[candidate]:
            self._mar = True

        return

    def _detect_multivariate(
        self,
        missing_encoded_values: pd.Series,
        numeric_candidates: List[str],
        categorical_candidates: List[str],
    ) -> Tuple[bool, Dict[str, bool]]:
        """
        Fit a single logistic regression of the missingness indicator on all
        candidate predictors jointly (numeric + one-hot categorical). This
        accounts for confounding that marginal, one-predictor-at-a-time screens
        can miss. A feature is flagged when the overall model fit is significant
        and at least one of its terms is significant.
        """
        # No multiple-testing correction across candidates: there is one joint model.
        self._set_candidate_test_count(1)

        term_columns: Dict[str, List[str]] = {}
        blocks = []

        for col in numeric_candidates:
            term_columns[col] = [col]
            blocks.append(self.df[[col]].astype(float))

        for col in categorical_candidates:
            dummies = pd.get_dummies(
                self.df[col], prefix=col, drop_first=True, dtype=float
            )
            term_columns[col] = list(dummies.columns)
            if dummies.shape[1]:
                blocks.append(dummies)

        if not blocks:
            return self._mar, self._mappings

        design = pd.concat(blocks, axis=1)
        design["__target__"] = missing_encoded_values.values
        design = design.dropna()

        target = design.pop("__target__")

        # Keep only informative (non-constant) predictor columns.
        predictor_cols = [
            c for c in design.columns if design[c].nunique(dropna=True) > 1
        ]

        if design.empty or target.nunique(dropna=True) < 2 or not predictor_cols:
            for col in term_columns:
                self._mappings[col] = False
            return self._mar, self._mappings

        fit_design = design.loc[:, predictor_cols].reset_index(drop=True)
        fit_design["new_column"] = 1.0  # intercept

        try:
            model_result = self._fit_logistic(target.reset_index(drop=True), fit_design)
        except Exception:
            for col in term_columns:
                self._mappings[col] = False
            return self._mar, self._mappings

        model_fit_ok = self._is_model_fit_significant(
            model_result
        ) and self._is_lrt_significant(model_result)

        for col, terms in term_columns.items():
            present_terms = [t for t in terms if t in predictor_cols]
            significant = model_fit_ok and self._is_group_significant(
                model_result, present_terms
            )
            self._mappings[col] = bool(significant)
            if self._mappings[col]:
                self._mar = True

        return self._mar, self._mappings

    def _clean_data(
        self, missing_encoded_values: pd.Series, candidate: str
    ) -> Tuple[pd.Series, pd.DataFrame]:
        """
        Cleans the data by removing rows with missing values in the candidate feature.

        Args:
            missing_encoded_values (pd.Series): A series indicating missing values in the target feature.
            candidate (str): The candidate feature to clean.

        Returns:
            Tuple[pd.Series, pd.DataFrame]: The cleaned target values and candidate DataFrame.
        """
        candidate_missing_indexes = self.df[self.df[candidate].isna()].index

        cleaned_candidate_values = self.df[candidate].drop(candidate_missing_indexes)
        cleaned_target_values = missing_encoded_values.drop(candidate_missing_indexes)

        if cleaned_target_values.empty or cleaned_candidate_values.empty:
            return pd.Series(), pd.DataFrame()

        cleaned_target_values.reset_index(drop=True, inplace=True)
        cleaned_candidate_values.reset_index(drop=True, inplace=True)

        df_candidate = cleaned_candidate_values.to_frame()
        df_candidate["new_column"] = 1

        return cleaned_target_values, df_candidate

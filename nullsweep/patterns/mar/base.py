import pandas as pd
import statsmodels.api as sm
from abc import ABC, abstractmethod
from typing import Dict, Tuple, Any
from ...config import DataType


class MarTypeLogisticDetector(ABC):
    """
    A class to screen for evidence consistent with Missing At Random (MAR)
    patterns using logistic regression.

    Attributes:
        df (DataType): The DataFrame containing the data.
        feature (str): The feature/column to check for missing data patterns.
        p_value_threshold (float): The threshold for p-values to consider a predictor significant.
        pseudo_r_squared_threshold (float): The threshold for pseudo R-squared to consider the model fit significant.
    """

    def __init__(
        self,
        df: DataType,
        feature: str,
        p_value_threshold: float = 0.05,
        pseudo_r_squared_threshold: float = 0.2,
        include_categorical: bool = True,
        multivariate: bool = False,
    ):
        if df is None:
            raise TypeError("'df' must not be None.")
        if not isinstance(feature, str) or not feature:
            raise TypeError("'feature' must be a non-empty string.")
        if isinstance(p_value_threshold, bool) or not isinstance(
            p_value_threshold, (int, float)
        ):
            raise TypeError("'p_value_threshold' must be a numeric value.")
        if not (0 < p_value_threshold < 1):
            raise ValueError("'p_value_threshold' must be in the range (0, 1).")
        if isinstance(pseudo_r_squared_threshold, bool) or not isinstance(
            pseudo_r_squared_threshold, (int, float)
        ):
            raise TypeError("'pseudo_r_squared_threshold' must be a numeric value.")
        if not (0 < pseudo_r_squared_threshold < 1):
            raise ValueError(
                "'pseudo_r_squared_threshold' must be in the range (0, 1)."
            )
        if not isinstance(include_categorical, bool):
            raise TypeError("'include_categorical' must be a bool.")
        if not isinstance(multivariate, bool):
            raise TypeError("'multivariate' must be a bool.")
        self.df = df
        self.feature = feature
        self._mar = False
        self._mappings = {}
        self.p_value_threshold = p_value_threshold
        self.pseudo_r_squared_threshold = pseudo_r_squared_threshold
        self.include_categorical = include_categorical
        self.multivariate = multivariate
        self._candidate_test_count = 1

    @abstractmethod
    def detect_pattern(self) -> Tuple[bool, Dict[str, bool]]:
        """
        Detects whether observed predictors provide evidence consistent with
        a MAR mechanism for the specified feature.

        Returns:
            Tuple[bool, Dict[str, bool]]: A tuple containing a boolean indicating
                whether any MAR evidence is detected and a dictionary with
                candidate features and their evidence status.
        """
        pass

    def _check_candidate(self, missing_encoded_values: Any, candidate: str) -> None:
        """
        Checks if the candidate feature provides MAR evidence and updates the mappings.

        Args:
            missing_encoded_values (Any): A series indicating missing values in the target feature.
            candidate (str): The candidate feature to check.
        """
        pass

    def _set_candidate_test_count(self, count: int) -> None:
        """
        Sets the number of candidate tests for multiple testing correction.

        Args:
            count (int): The number of candidate tests.
        """
        if isinstance(count, bool) or not isinstance(count, int):
            raise TypeError("'count' must be an integer.")
        self._candidate_test_count = max(1, count)

    def _effective_p_value_threshold(self) -> float:
        """
        Calculates the effective p-value threshold for multiple testing correction.

        Returns:
            float: The effective p-value threshold.
        """
        return self.p_value_threshold / self._candidate_test_count

    def _clean_data(
        self, missing_encoded_values: Any, candidate: str
    ) -> Tuple[Any, DataType]:
        """
        Cleans the data by removing rows with missing values in the candidate feature.

        Args:
            missing_encoded_values (Any): A series indicating missing values in the target feature.
            candidate (str): The candidate feature to clean.

        Returns:
            Tuple[Any, DataType]: The cleaned target values and candidate DataFrame.
        """
        pass

    def _fit_logistic(
        self, cleaned_target_values: pd.Series, df_candidate: "pd.DataFrame"
    ) -> Any:
        """
        Fits a logistic regression model to the cleaned data.

        Args:
            cleaned_target_values (pd.Series): The cleaned target values.
            df_candidate (pd.DataFrame): The cleaned candidate DataFrame.

        Returns:
            Any: The fitted logistic regression model results.
        """
        try:
            logit_model = sm.Logit(cleaned_target_values, df_candidate)
            result = logit_model.fit(disp=False)
            return result
        except Exception as e:
            raise ValueError(
                f"Logistic regression model fitting failed. Ensure the data is appropriate for logistic regression. Error details: {e}"
            )

    def _evaluate_mar(self, model_result: Any, candidate: str) -> bool:
        """
        Evaluates if the model results provide MAR evidence for the candidate feature.

        Args:
            model_result (Any): The results of the fitted logistic regression model.
            candidate (str): The candidate feature being evaluated.

        Returns:
            bool: True if MAR evidence is detected, False otherwise.
        """
        return (
            self._is_predictor_significant(model_result, candidate)
            and self._is_model_fit_significant(model_result)
            and self._is_lrt_significant(model_result)
        )

    def _is_predictor_significant(self, model_result: Any, candidate: str) -> bool:
        """
        Checks if the predictor's p-value is significant.

        Args:
            model_result (Any): The results of the fitted logistic regression model.
            candidate (str): The candidate feature being evaluated.

        Returns:
            bool: True if the predictor is significant, False otherwise.
        """
        return model_result.pvalues[candidate] < self._effective_p_value_threshold()

    def _is_group_significant(self, model_result: Any, term_columns: list) -> bool:
        """
        Checks if any term in a group of design columns is significant. Used for
        categorical predictors (one-hot dummies) and the multivariable model,
        where a single original feature maps to one or more design columns.

        Args:
            model_result (Any): The results of the fitted logistic regression model.
            term_columns (list): The design-matrix column names for the feature.

        Returns:
            bool: True if at least one term is significant, False otherwise.
        """
        threshold = self._effective_p_value_threshold()
        return any(
            float(model_result.pvalues.get(col, 1.0)) < threshold
            for col in term_columns
        )

    def _evaluate_mar_group(self, model_result: Any, term_columns: list) -> bool:
        """
        Group analogue of ``_evaluate_mar``: a categorical/multivariable feature
        provides MAR evidence when at least one of its terms is significant and
        the overall model fit is significant (pseudo R-squared and LRT).
        """
        return (
            self._is_group_significant(model_result, term_columns)
            and self._is_model_fit_significant(model_result)
            and self._is_lrt_significant(model_result)
        )

    def _is_model_fit_significant(self, model_result: Any) -> bool:
        """
        Checks if the model's pseudo R-squared is significant.

        Args:
            model_result (Any): The results of the fitted logistic regression model.

        Returns:
            bool: True if the model fit is significant, False otherwise.
        """
        return model_result.prsquared > self.pseudo_r_squared_threshold

    def _is_lrt_significant(self, model_result: Any) -> bool:
        """
        Checks if the model's log-likelihood ratio test (LRT) is significant.

        Args:
            model_result (Any): The results of the fitted logistic regression model.

        Returns:
            bool: True if the LRT is significant, False otherwise.
        """
        return model_result.llr_pvalue < self._effective_p_value_threshold()

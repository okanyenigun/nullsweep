import pandas as pd
from typing import Tuple, Union
from .base import ADataFramePatternDetector


class PandasDFPatternDetector(ADataFramePatternDetector):
    """
    Detects monotone patterns of missing data in a pandas DataFrame.
    """

    def __init__(self, df: pd.DataFrame):
        """
        Args:
            df (pd.DataFrame): The pandas DataFrame to analyze for missing data patterns.

        Raises:
            TypeError: If 'df' is not a pandas DataFrame.
        """

        if not isinstance(df, pd.DataFrame):
            raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")
        super().__init__(df)

    def detect_univariate(self) -> Union[str, None]:
        """
        Detects if there is a univariate pattern of missing data in the DataFrame.

        Returns:
            Union[str, None]: The column with a univariate missing pattern or None if no such pattern is found.
        """
        missing_counts = self.df.isna().sum()

        for col, count in missing_counts.items():
            if count > 0 and (missing_counts.drop(col) == 0).all():
                return col
        return None

    def detect_monotone(self) -> Tuple[bool, pd.DataFrame]:
        """
        Detects if there is a monotone pattern of missing data in the DataFrame.

        Returns:
            Tuple[bool, pd.DataFrame]: A tuple containing a boolean indicating if a monotone pattern is found and the corresponding monotone matrix.
        """
        df_na = self.df.isna()
        columns_with_missing = [col for col in df_na.columns if df_na[col].any()]

        if not columns_with_missing:
            return False, pd.DataFrame()

        implication, monotone = self._monotone_implications(
            df_na[columns_with_missing].to_numpy()
        )

        monotone_matrix = pd.DataFrame(
            implication, index=columns_with_missing, columns=columns_with_missing
        )

        return monotone, monotone_matrix

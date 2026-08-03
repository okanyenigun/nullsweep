import polars as pl
from typing import Optional, Tuple
from .base import ADataFramePatternDetector


class PolarsDFPatternDetector(ADataFramePatternDetector):
    """
    Detects monotone patterns of missing data in a Polars DataFrame.
    """

    def __init__(self, df: pl.DataFrame):
        """
        Args:
            df (pl.DataFrame): The Polars DataFrame to analyze for missing data patterns.

        Raises:
            TypeError: If 'df' is not a Polars DataFrame.
        """
        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__}.")
        super().__init__(df)

    def detect_univariate(self) -> Optional[str]:
        """
        Detects if there is a univariate pattern of missing data in the DataFrame.

        Returns:
            Optional[str]: The column with a univariate missing pattern or None if no such pattern is found.
        """
        missing_counts = self.df.null_count()

        for col in missing_counts.columns:
            count = missing_counts[col][0]
            if count > 0:
                other_missing = sum(
                    missing_counts[c][0] for c in missing_counts.columns if c != col
                )
                if other_missing == 0:
                    return col
        return None

    def detect_monotone(self) -> Tuple[bool, pl.DataFrame]:
        """
        Detects if there is a monotone pattern of missing data in the DataFrame.

        Returns:
            Tuple[bool, pl.DataFrame]: A tuple containing a boolean indicating if a monotone pattern is found and the corresponding monotone matrix.
        """
        null_df = self.df.select(
            [pl.col(c).is_null().alias(c) for c in self.df.columns]
        )

        mask_all = null_df.to_numpy()
        columns = list(self.df.columns)
        has_missing = mask_all.any(axis=0)
        columns_with_missing = [col for col, flag in zip(columns, has_missing) if flag]

        if not columns_with_missing:
            return False, pl.DataFrame()

        keep_idx = [i for i, flag in enumerate(has_missing) if flag]
        implication, monotone = self._monotone_implications(mask_all[:, keep_idx])

        monotone_matrix_pl = pl.DataFrame(
            {col: implication[i].tolist() for i, col in enumerate(columns_with_missing)}
        )

        return monotone, monotone_matrix_pl

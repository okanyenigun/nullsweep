import pandas as pd
import dask.dataframe as dd
from typing import Tuple, Union
from .base import ADataFramePatternDetector


class DaskDFPatternDetector(ADataFramePatternDetector):

    def detect_univariate(self) -> Union[str, None]:
        # 1) Count missing per column (yields a pandas Series after compute)
        missing_counts: pd.Series = self.df.isna().sum().compute()

        # 2) Look for a column whose only missing values are in itself
        for col, count in missing_counts.items():
            others_zero = (missing_counts.drop(col) == 0).all()
            if count > 0 and others_zero:
                return col
        return None
    
    def detect_monotone(self) -> Tuple[bool, pd.DataFrame]:
        # 1) Create a lazy boolean mask of missingness
        df_na: dd.DataFrame = self.df.isna()

        # 2) Find which columns have any missing values
        missing_any: pd.Series = df_na.any().compute()
        cols_with_na = [c for c, has in missing_any.items() if has]

        if not cols_with_na:
            return False, pd.DataFrame()

        # 3) Prepare the result matrix as a small pandas DataFrame
        monotone_matrix = pd.DataFrame(False, index=cols_with_na, columns=cols_with_na)
        implications = {}

        # 4) For each ordered pair, check whether col1 missing implies col2 missing.
        for col1 in cols_with_na:
            for col2 in cols_with_na:
                if col1 == col2:
                    continue

                is_monotone = (
                    (df_na[col2] | (~df_na[col1]))
                    .all()
                    .compute()
                )
                implications[(col1, col2)] = bool(is_monotone)
                if is_monotone:
                    monotone_matrix.loc[col1, col2] = True

        if len(cols_with_na) < 2:
            return False, monotone_matrix

        missing_counts = df_na[cols_with_na].sum().compute()
        ordered_columns = sorted(
            cols_with_na,
            key=lambda col: (missing_counts[col], cols_with_na.index(col)),
        )

        # 5) A dataset-level monotone pattern requires all adjacent missingness
        # sets in the sorted order to be nested.
        has_monotone = all(
            implications.get((ordered_columns[i], ordered_columns[i + 1]), False)
            for i in range(len(ordered_columns) - 1)
        )
        return has_monotone, monotone_matrix

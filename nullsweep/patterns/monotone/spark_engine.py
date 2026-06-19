import pandas as pd
from typing import Tuple, Union
from .base import ADataFramePatternDetector

try:
    from pyspark.sql.functions import col, isnan
    SPARK_AVAILABLE = True
except ImportError:
    SparkDataFrame = None
    SPARK_AVAILABLE = False


class SparkDFPatternDetector(ADataFramePatternDetector):
    """
    PySpark DataFrame pattern detector for missing data patterns.
    """

    def _is_numeric_column(self, column_name: str) -> bool:
        """Check if a column is numeric type."""
        column_type = dict(self.df.dtypes)[column_name]
        numeric_types = ['int', 'bigint', 'float', 'double', 'decimal']
        return any(numeric_type in column_type.lower() for numeric_type in numeric_types)

    def _get_missing_condition(self, column_name: str):
        """Get the appropriate missing value condition based on column type."""
        if self._is_numeric_column(column_name):
            return col(column_name).isNull() | isnan(col(column_name))
        else:
            # For string columns, also check for common string representations of missing values
            return (col(column_name).isNull() | 
                   (col(column_name) == "") | 
                   (col(column_name) == "NaN") | 
                   (col(column_name) == "nan") |
                   (col(column_name) == "null") |
                   (col(column_name) == "NULL"))

    def detect_univariate(self) -> Union[str, None]:
        if not SPARK_AVAILABLE:
            raise ImportError(
                "PySpark is not available. Please install pyspark to use Spark engine.")

        # Count missing values per column
        missing_counts = {}
        for column in self.df.columns:
            missing_condition = self._get_missing_condition(column)
            missing_count = self.df.filter(missing_condition).count()
            missing_counts[column] = missing_count

        # Check for univariate pattern
        for col_name, count in missing_counts.items():
            if count > 0:
                # Check if all other columns have zero missing values
                others_zero = all(missing_counts[other_col] == 0
                                  for other_col in missing_counts.keys()
                                  if other_col != col_name)
                if others_zero:
                    return col_name
        return None

    def detect_monotone(self) -> Tuple[bool, pd.DataFrame]:
        if not SPARK_AVAILABLE:
            raise ImportError(
                "PySpark is not available. Please install pyspark to use Spark engine.")

        # Create boolean DataFrame for missing values
        missing_df = self.df.select([
            self._get_missing_condition(c).alias(c)
            for c in self.df.columns
        ])

        # Find columns with any missing values
        cols_with_na = []
        missing_counts = {}
        for column in self.df.columns:
            missing_count = missing_df.filter(col(column) == True).count()
            missing_counts[column] = missing_count
            if missing_count > 0:
                cols_with_na.append(column)

        if not cols_with_na:
            return False, pd.DataFrame()

        # Create monotone matrix
        monotone_matrix = pd.DataFrame(
            False, index=cols_with_na, columns=cols_with_na)
        implications = {}

        # Check whether each ordered pair satisfies col1 missing -> col2 missing.
        for col1 in cols_with_na:
            for col2 in cols_with_na:
                if col1 == col2:
                    continue

                condition_df = missing_df.select(
                    (col(col2) | (~col(col1))).alias("condition")
                )

                false_count = condition_df.filter(
                    col("condition") == False).count()
                is_monotone = (false_count == 0)
                implications[(col1, col2)] = is_monotone

                if is_monotone:
                    monotone_matrix.loc[col1, col2] = True

        if len(cols_with_na) < 2:
            return False, monotone_matrix

        ordered_columns = sorted(
            cols_with_na,
            key=lambda column: (missing_counts[column], cols_with_na.index(column)),
        )

        # A dataset-level monotone pattern requires one nested ordering across
        # all incomplete columns, not just one compatible pair.
        has_monotone = all(
            implications.get((ordered_columns[i], ordered_columns[i + 1]), False)
            for i in range(len(ordered_columns) - 1)
        )
        return has_monotone, monotone_matrix

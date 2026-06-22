import pandas as pd
from typing import List, Union, Optional
from ...bases.handler import AHandler


class ColumnDeleterPandas(AHandler):
    """
    A class to delete columns from a DataFrame.
    """
    def __init__(
        self,
        column: Optional[Union[str, List[str]]] = None,
        threshold: Optional[Union[float, int]] = None,
    ):
        if threshold is not None and not isinstance(threshold, (int, float)):
            raise TypeError("Threshold must be an integer, a float, or None.")
        if isinstance(threshold, float) and not (0 <= threshold <= 1):
            raise ValueError("If threshold is a float, it must be between 0.0 and 1.0.")
        if isinstance(threshold, int) and threshold < 0:
            raise ValueError("If threshold is an integer, it must be non-negative.")

        self.columns = column
        self.threshold = threshold
        self.columns_to_delete = None

    def fit(self, df: pd.DataFrame) -> 'ColumnDeleterPandas':
        if self.columns is None:
            missing_counts = df.isnull().sum()
            if self.threshold is None:
                self.columns_to_delete = missing_counts[missing_counts > 0].index.tolist()
            elif isinstance(self.threshold, int):
                self.columns_to_delete = missing_counts[missing_counts >= self.threshold].index.tolist()
            else:
                missing_ratios = missing_counts / len(df)
                self.columns_to_delete = missing_ratios[missing_ratios >= self.threshold].index.tolist()
        else:
            requested = [self.columns] if isinstance(self.columns, str) else list(self.columns)
            self.columns_to_delete = [col for col in requested if col in df.columns]

            if not self.columns_to_delete:
                raise ValueError(
                    f"None of the specified columns {self.columns} exist in the DataFrame."
                )
        
        return self
    
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.columns_to_delete:
            return df.drop(columns=self.columns_to_delete)
        else:
            raise ValueError(
                "No columns to delete. Please ensure the `fit` method has been called successfully."
            )
    

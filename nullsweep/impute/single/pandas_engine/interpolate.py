import pandas as pd
from ....bases.handler import AHandler


class LinearInterpolationImputerPandas(AHandler):

    """
    A class that applies linear interpolation to impute missing values in a pandas Series.
    Mimics the behavior of scikit-learn transformers with fit, fit_transform, and transform methods.
    """

    def __init__(self, column: str, method: str="linear", **kwargs):
        self.column = column
        self.method = method
        self.is_fitted = False

    def fit(self, df: pd.DataFrame) -> "LinearInterpolationImputerPandas":
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")
        if df.empty:
            raise ValueError("Cannot fit an imputer on an empty DataFrame.")

        self.is_fitted = True
        return self
    
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if not self.is_fitted:
            raise RuntimeError("This LinearInterpolationImputer instance is not fitted yet. "
                               "Call 'fit' before calling 'transform'.")
        if self.column not in df.columns:
            raise ValueError(f"Column '{self.column}' not found in the DataFrame.")
        
        df[self.column] = df[self.column].interpolate(method=self.method, limit_direction='both')
        return df

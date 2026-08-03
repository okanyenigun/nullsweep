import inspect
import pandas as pd
import polars as pl
from typing import Type, Dict, Any, Set, Tuple


class Structs:
    """
    A class that contains utility functions
    """

    @staticmethod
    def detect_series_type(series: pd.Series) -> str:
        """
        Detects the type of a pandas Series as one of "continuous", "categorical", or "date".

        Args:
            series (pd.Series): The pandas Series to be analyzed.

        Returns:
            str: The type of the series - "continuous", "categorical", or "date".
        """
        if series is None:
            raise TypeError("'series' must not be None.")
        if not isinstance(series, pd.Series):
            raise TypeError(f"Expected a pandas Series, got {type(series).__name__}.")
        if pd.api.types.is_datetime64_any_dtype(
            series
        ) or pd.api.types.is_timedelta64_dtype(series):
            return "date"
        elif pd.api.types.is_numeric_dtype(series):
            return "continuous"
        else:
            return "categorical"

    @staticmethod
    def detect_series_type_polars(series: pl.Series) -> str:
        """
        Detects the type of a Polars Series as one of "continuous", "categorical", or "date".

        Args:
            series (pl.Series): The Polars Series to be analyzed.

        Returns:
            str: The type of the series - "continuous", "categorical", or "date".
        """
        if series is None:
            raise TypeError("'series' must not be None.")
        if not isinstance(series, pl.Series):
            raise TypeError(f"Expected a Polars Series, got {type(series).__name__}.")
        dtype = series.dtype
        if dtype.is_temporal():
            return "date"
        elif dtype.is_numeric():
            return "continuous"
        elif dtype == pl.Categorical:
            return "categorical"
        else:
            return "categorical"

    @staticmethod
    def get_class_init_params(cls: Type) -> Tuple[Set[str], bool]:
        """
        Inspects a class's ``__init__`` signature.

        Args:
            cls (Type): The class to inspect.

        Returns:
            Tuple[Set[str], bool]: The set of explicit keyword parameter names
            (excluding ``self`` and any ``*args``/``**kwargs``), and a boolean
            indicating whether the constructor accepts arbitrary keyword
            arguments (``**kwargs``).
        """
        if cls is None:
            raise TypeError("'cls' must not be None.")
        if not inspect.isclass(cls):
            raise TypeError(f"'cls' must be a class, got {type(cls).__name__}.")
        init_signature = inspect.signature(cls.__init__)

        init_params: Set[str] = set()
        accepts_var_keyword = False

        for param_name, param in init_signature.parameters.items():
            if param_name == "self":
                continue
            if param.kind == inspect.Parameter.VAR_KEYWORD:
                accepts_var_keyword = True
                continue
            if param.kind == inspect.Parameter.VAR_POSITIONAL:
                continue
            init_params.add(param_name)

        return init_params, accepts_var_keyword

    @staticmethod
    def filter_kwargs_for_class(cls: Type, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Filters the input parameters to match the parameters of the specified class

        Args:
            cls (Type): The class to match the parameters against.
            params (Dict[str, Any]): The input parameters to be filtered.

        Returns:
            Dict[str, Any]: The filtered parameters that match the class parameters.
        """
        if cls is None:
            raise TypeError("'cls' must not be None.")
        if not inspect.isclass(cls):
            raise TypeError(f"'cls' must be a class, got {type(cls).__name__}.")
        if params is None:
            raise TypeError("'params' must not be None.")
        if not isinstance(params, dict):
            raise TypeError(f"'params' must be a dict, got {type(params).__name__}.")
        init_params, _ = Structs.get_class_init_params(cls)

        matched_params = {
            key: value for key, value in params.items() if key in init_params
        }

        return matched_params

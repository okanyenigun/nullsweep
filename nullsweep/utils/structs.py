import inspect
import pandas as pd
from typing import Type, Dict, Any, Set, Tuple
from .optional import import_optional_module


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
        if pd.api.types.is_datetime64_any_dtype(series) or pd.api.types.is_timedelta64_dtype(series):
            return "date"
        elif pd.api.types.is_numeric_dtype(series):
                return "continuous"
        else:
            return "categorical"
        
    @staticmethod
    def detect_series_type_polars(series) -> str:
        """
        Detects the type of a Polars Series as one of "continuous", "categorical", or "date".

        Args:
            series (pl.Series): The Polars Series to be analyzed.

        Returns:
            str: The type of the series - "continuous", "categorical", or "date".
        """
        pl = import_optional_module("polars", "polars", "Polars support")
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
        init_params, _ = Structs.get_class_init_params(cls)

        matched_params = {key: value for key, value in params.items() if key in init_params}

        return matched_params

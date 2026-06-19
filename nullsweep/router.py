from importlib import import_module
from typing import Any, Dict, Iterable, Optional, Union
from .bases.handler import AHandler
from .utils.structs import Structs


class ImputeFactory:

    def __init__(self):
        self._methods = {
            "delete_column": ("nullsweep.deletion.factory", "ColumnDeleterFactory"),
            "listwise": ("nullsweep.deletion.factory", "ListWiseDeleterFactory"),
            "flag": ("nullsweep.flag.factory", "MissingIndicatorFactory"),
            "knn": ("nullsweep.impute.multi.knn.factory", "KnnFactory"),
            "mice": ("nullsweep.impute.multi.mice.factory", "MiceFactory"),
            "regression": ("nullsweep.impute.multi.regression.factory", "RegressionFactory"),
            "mean": ("nullsweep.impute.single.factory", "SimpleImputeFactory"),
            "median": ("nullsweep.impute.single.factory", "SimpleImputeFactory"),
            "most_frequent": ("nullsweep.impute.single.factory", "SimpleImputeFactory"),
            "least_frequent": ("nullsweep.impute.single.factory", "SimpleImputeFactory"),
            "constant": ("nullsweep.impute.single.factory", "SimpleImputeFactory"),
            "interpolate": ("nullsweep.impute.single.factory", "SimpleImputeFactory"),
            "backfill": ("nullsweep.impute.single.factory", "SimpleImputeFactory"),
            "forwardfill": ("nullsweep.impute.single.factory", "SimpleImputeFactory"),
            "auto": ("nullsweep.impute.single.factory", "SimpleImputeFactory"),
        }

    def _load_factory(self, strategy: str):
        module_path, class_name = self._methods[strategy]
        module = import_module(module_path)
        return getattr(module, class_name)

    def create_imputer(
            self, 
            strategy: str, 
            data_engine: str,
            column: Optional[Union[Iterable, str]], 
            fill_value: Optional[Any], 
            strategy_params: Optional[Dict[str, Any]],
            **kwargs
            ) -> AHandler:
        
        if strategy not in self._methods:
            raise RuntimeError(f"Unsupported strategy '{strategy}'." 
                               f"Supported strategies are: {list(self._methods.keys())}")

        operator_factory = self._load_factory(strategy)
        operator_class = operator_factory.get_handler(data_engine)

        params = {
            "impute_strategy": strategy,
            "column": column,
            "fill_value": fill_value,
            "strategy_params": strategy_params
        }

        params.update(kwargs)

        atts = Structs.filter_kwargs_for_class(operator_class, params)

        operator = operator_class(**atts)

        return operator

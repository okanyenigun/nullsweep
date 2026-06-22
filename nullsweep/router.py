import warnings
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

        init_params, accepts_var_keyword = Structs.get_class_init_params(operator_class)

        if accepts_var_keyword:
            atts = params
        else:
            atts = {key: value for key, value in params.items() if key in init_params}
            self._warn_dropped_kwargs(
                strategy, operator_class, init_params, kwargs, fill_value, strategy_params
            )

        operator = operator_class(**atts)

        return operator

    @staticmethod
    def _warn_dropped_kwargs(
            strategy: str,
            operator_class: type,
            init_params: set,
            kwargs: Dict[str, Any],
            fill_value: Optional[Any],
            strategy_params: Optional[Dict[str, Any]],
            ) -> None:
        """
        Warn about user-supplied arguments that the selected handler does not
        accept and were silently dropped (commonly typos, e.g. ``n_neighbours``
        instead of ``n_neighbors``).

        Framework scaffolding (``impute_strategy``/``column``) is never reported.
        ``fill_value`` and ``strategy_params`` are reported only when the user
        actually set them, since they default to ``None`` on every call.
        """
        user_supplied: Dict[str, Any] = dict(kwargs)
        if fill_value is not None:
            user_supplied["fill_value"] = fill_value
        if strategy_params is not None:
            user_supplied["strategy_params"] = strategy_params

        dropped = [key for key in user_supplied if key not in init_params]
        if not dropped:
            return

        accepted = sorted(init_params)
        warnings.warn(
            f"Ignoring unexpected keyword argument(s) {dropped} for strategy "
            f"'{strategy}' (handler '{operator_class.__name__}'). They were dropped "
            f"and had no effect — check for typos. "
            f"Accepted parameters: {accepted}.",
            stacklevel=3,
        )

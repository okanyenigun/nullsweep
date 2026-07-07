from ...config import DataType, dispatch_on_frame
from ...utils.optional import import_optional_class


class SimpleImputeFactory:

    _PANDAS = ("nullsweep.impute.single.pandas_engine.manager", "SingleImputationPandas", "pandas")
    _POLARS = ("nullsweep.impute.single.polars_engine.manager", "SingleImputationPolars", "polars")

    @staticmethod
    def get_handler(df: DataType):
        module_path, class_name, extra = dispatch_on_frame(
            df, pandas=SimpleImputeFactory._PANDAS, polars=SimpleImputeFactory._POLARS
        )
        return import_optional_class(module_path, class_name, extra, "Single imputation")

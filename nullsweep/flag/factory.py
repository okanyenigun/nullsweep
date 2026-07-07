from ..config import DataType, dispatch_on_frame
from ..utils.optional import import_optional_class


class MissingIndicatorFactory:

    _PANDAS = ("nullsweep.flag.pandas_engine.indicator", "MissingIndicatorPandas", "pandas")
    _POLARS = ("nullsweep.flag.polars_engine.indicator", "MissingIndicatorPolars", "polars")

    @staticmethod
    def get_handler(df: DataType):
        module_path, class_name, extra = dispatch_on_frame(
            df, pandas=MissingIndicatorFactory._PANDAS, polars=MissingIndicatorFactory._POLARS
        )
        return import_optional_class(module_path, class_name, extra, "Missing indicator")

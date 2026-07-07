from ..bases.handler import AHandler
from ..config import DataType, dispatch_on_frame
from ..utils.optional import import_optional_class


class ColumnDeleterFactory:

    _PANDAS = ("nullsweep.deletion.pandas_engine.column", "ColumnDeleterPandas", "pandas")
    _POLARS = ("nullsweep.deletion.polars_engine.column", "ColumnDeleterPolars", "polars")

    @staticmethod
    def get_handler(df: DataType) -> AHandler:
        module_path, class_name, extra = dispatch_on_frame(
            df, pandas=ColumnDeleterFactory._PANDAS, polars=ColumnDeleterFactory._POLARS
        )
        return import_optional_class(module_path, class_name, extra, "Column deletion")


class ListWiseDeleterFactory:

    _PANDAS = ("nullsweep.deletion.pandas_engine.listwise", "ListWiseDeleterPandas", "pandas")
    _POLARS = ("nullsweep.deletion.polars_engine.listwise", "ListWiseDeleterPolars", "polars")

    @staticmethod
    def get_handler(df: DataType) -> AHandler:
        module_path, class_name, extra = dispatch_on_frame(
            df, pandas=ListWiseDeleterFactory._PANDAS, polars=ListWiseDeleterFactory._POLARS
        )
        return import_optional_class(module_path, class_name, extra, "Listwise deletion")

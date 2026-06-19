from ..bases.handler import AHandler
from ..utils.optional import import_optional_class


def _load_handler(handler_map, data_engine: str, feature: str):
    if data_engine not in handler_map:
        raise ValueError(f"Unsupported data engine. Choose from {list(handler_map.keys())}. Sent: {data_engine}")

    module_path, class_name, extra = handler_map[data_engine]
    return import_optional_class(module_path, class_name, extra, feature)


class ColumnDeleterFactory:

    _handler_map = {
        "pandas": ("nullsweep.deletion.pandas_engine.column", "ColumnDeleterPandas", "pandas"),
        "polars": ("nullsweep.deletion.polars_engine.column", "ColumnDeleterPolars", "polars"),
        "dask": ("nullsweep.deletion.dask_engine.column", "ColumnDeleterDask", "dask"),
        "pyspark": ("nullsweep.deletion.spark_engine.column", "ColumnDeleterSpark", "spark"),
    }

    @staticmethod
    def get_handler(data_engine: str) -> AHandler:
        return _load_handler(ColumnDeleterFactory._handler_map, data_engine, "Column deletion")
    

class ListWiseDeleterFactory:

    _handler_map = {
        "pandas": ("nullsweep.deletion.pandas_engine.listwise", "ListWiseDeleterPandas", "pandas"),
        "polars": ("nullsweep.deletion.polars_engine.listwise", "ListWiseDeleterPolars", "polars"),
        "dask": ("nullsweep.deletion.dask_engine.listwise", "ListWiseDeleterDask", "dask"),
        "pyspark": ("nullsweep.deletion.spark_engine.listwise", "ListWiseDeleterSpark", "spark"),
    }

    @staticmethod
    def get_handler(data_engine: str) -> AHandler:
        return _load_handler(ListWiseDeleterFactory._handler_map, data_engine, "Listwise deletion")

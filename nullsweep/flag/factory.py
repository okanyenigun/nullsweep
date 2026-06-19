from ..utils.optional import import_optional_class


class MissingIndicatorFactory:

    _handler_map = {
        "pandas": ("nullsweep.flag.pandas_engine.indicator", "MissingIndicatorPandas", "pandas"),
        "polars": ("nullsweep.flag.polars_engine.indicator", "MissingIndicatorPolars", "polars"),
        "dask": ("nullsweep.flag.dask_engine.indicator", "MissingIndicatorDask", "dask"),
        "pyspark": ("nullsweep.flag.spark_engine.indicator", "MissingIndicatorSpark", "spark"),
    }

    @staticmethod
    def get_handler(data_engine: str):
        if data_engine not in MissingIndicatorFactory._handler_map:
            raise ValueError(f"Unsupported data engine. Choose from {list(MissingIndicatorFactory._handler_map.keys())}. Sent: {data_engine}")

        module_path, class_name, extra = MissingIndicatorFactory._handler_map[data_engine]
        return import_optional_class(module_path, class_name, extra, "Missing indicator")

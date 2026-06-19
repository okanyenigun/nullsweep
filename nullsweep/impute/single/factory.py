from ...utils.optional import import_optional_class


class SimpleImputeFactory:

    _handler_map = {
        "pandas": ("nullsweep.impute.single.pandas_engine.manager", "SingleImputationPandas", "pandas"),
        "polars": ("nullsweep.impute.single.polars_engine.manager", "SingleImputationPolars", "polars"),
        "dask": ("nullsweep.impute.single.dask_engine.manager", "SingleImputationDask", "dask"),
        "pyspark": ("nullsweep.impute.single.spark_engine.manager", "SingleImputationSpark", "spark"),
    }

    @staticmethod
    def get_handler(data_engine: str):
        if data_engine not in SimpleImputeFactory._handler_map:
            raise ValueError(f"Unsupported data engine. Choose from {list(SimpleImputeFactory._handler_map.keys())}. Sent: {data_engine}")

        module_path, class_name, extra = SimpleImputeFactory._handler_map[data_engine]
        return import_optional_class(module_path, class_name, extra, "Single imputation")

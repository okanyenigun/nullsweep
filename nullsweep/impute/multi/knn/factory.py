from ....utils.optional import import_optional_class


class KnnFactory:

    _handler_map = {
        "pandas": ("nullsweep.impute.multi.knn.pandas_engine.knn", "KNNImputerWrapper", "ml"),
        "polars": ("nullsweep.impute.multi.knn.pandas_engine.knn", "KNNImputerWrapper", "ml"),
        "dask": ("nullsweep.impute.multi.knn.pandas_engine.knn", "KNNImputerWrapper", "ml"),
        "pyspark": ("nullsweep.impute.multi.knn.pandas_engine.knn", "KNNImputerWrapper", "ml"),
    }

    @staticmethod
    def get_handler(data_engine: str):
        if data_engine not in KnnFactory._handler_map:
            raise ValueError(f"Unsupported data engine. Choose from {list(KnnFactory._handler_map.keys())}. Sent: {data_engine}")

        module_path, class_name, extra = KnnFactory._handler_map[data_engine]
        return import_optional_class(module_path, class_name, extra, "KNN imputation")

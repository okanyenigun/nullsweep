from ....utils.optional import import_optional_class


class RegressionFactory:

    _handler_map = {
        "pandas": ("nullsweep.impute.multi.regression.pandas_engine.regression", "RegressionImputer", "ml"),
        "polars": ("nullsweep.impute.multi.regression.pandas_engine.regression", "RegressionImputer", "ml"),
    }

    @staticmethod
    def get_handler(data_engine: str):
        if data_engine not in RegressionFactory._handler_map:
            raise ValueError(f"Unsupported data engine. Choose from {list(RegressionFactory._handler_map.keys())}. Sent: {data_engine}")

        module_path, class_name, extra = RegressionFactory._handler_map[data_engine]
        return import_optional_class(module_path, class_name, extra, "Regression imputation")

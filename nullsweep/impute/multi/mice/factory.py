from ....utils.optional import import_optional_class


class MiceFactory:

    _handler_map = {
        "pandas": ("nullsweep.impute.multi.mice.pandas_engine.mice", "MICEImputer", "ml"),
        "polars": ("nullsweep.impute.multi.mice.pandas_engine.mice", "MICEImputer", "ml"),
        "dask": ("nullsweep.impute.multi.mice.pandas_engine.mice", "MICEImputer", "ml"),
        "pyspark": ("nullsweep.impute.multi.mice.pandas_engine.mice", "MICEImputer", "ml"),
    }

    @staticmethod
    def get_handler(data_engine: str):
        if data_engine not in MiceFactory._handler_map:
            raise ValueError(f"Unsupported data engine. Choose from {list(MiceFactory._handler_map.keys())}. Sent: {data_engine}")

        module_path, class_name, extra = MiceFactory._handler_map[data_engine]
        return import_optional_class(module_path, class_name, extra, "MICE imputation")

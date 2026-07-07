from ....config import DataType, dispatch_on_frame
from ....utils.optional import import_optional_class


class MiceFactory:

    _PANDAS = ("nullsweep.impute.multi.mice.pandas_engine.mice", "MICEImputer", "ml")
    _POLARS = ("nullsweep.impute.multi.mice.pandas_engine.mice", "MICEImputer", "ml")

    @staticmethod
    def get_handler(df: DataType):
        module_path, class_name, extra = dispatch_on_frame(
            df, pandas=MiceFactory._PANDAS, polars=MiceFactory._POLARS
        )
        return import_optional_class(module_path, class_name, extra, "MICE imputation")

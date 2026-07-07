from ....config import DataType, dispatch_on_frame
from ....utils.optional import import_optional_class


class RegressionFactory:

    _PANDAS = ("nullsweep.impute.multi.regression.pandas_engine.regression", "RegressionImputer", "ml")
    _POLARS = ("nullsweep.impute.multi.regression.pandas_engine.regression", "RegressionImputer", "ml")

    @staticmethod
    def get_handler(df: DataType):
        module_path, class_name, extra = dispatch_on_frame(
            df, pandas=RegressionFactory._PANDAS, polars=RegressionFactory._POLARS
        )
        return import_optional_class(module_path, class_name, extra, "Regression imputation")

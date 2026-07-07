from ....config import DataType, dispatch_on_frame
from ....utils.optional import import_optional_class


class KnnFactory:

    _PANDAS = ("nullsweep.impute.multi.knn.pandas_engine.knn", "KNNImputerWrapper", "ml")
    _POLARS = ("nullsweep.impute.multi.knn.pandas_engine.knn", "KNNImputerWrapper", "ml")

    @staticmethod
    def get_handler(df: DataType):
        module_path, class_name, extra = dispatch_on_frame(
            df, pandas=KnnFactory._PANDAS, polars=KnnFactory._POLARS
        )
        return import_optional_class(module_path, class_name, extra, "KNN imputation")

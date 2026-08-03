from typing import Type
from ...config import DataType, get_engine
from ...bases.handler import AHandler
from .pandas_engine.manager import SingleImputationPandas
from .polars_engine.manager import SingleImputationPolars


class SimpleImputeFactory:
    """
    Factory class to create handlers for single column imputation based on the DataFrame engine (pandas or polars).
    """

    def __init__(self):
        self.registry = {
            "pandas": SingleImputationPandas,
            "polars": SingleImputationPolars,
        }

    def get_handler(self, df: DataType) -> Type[AHandler]:
        """
        Get the appropriate handler class for single column imputation based on the DataFrame engine.

        Args:
            df (DataType): The DataFrame for which to get the single column imputer handler.

        Raises:
            TypeError: If 'df' is None.
            NotImplementedError: If no handler is registered for the DataFrame engine.

        Returns:
            Type[AHandler]: The handler class for single column imputation based on the DataFrame engine.
        """
        if df is None:
            raise TypeError("DataFrame must not be None.")
        engine = get_engine(df)
        handler = self.registry.get(engine)
        if handler is None:
            raise NotImplementedError(
                f"Engine '{engine}' is recognised by get_engine but has no registered "
                f"handler in {self.__class__.__name__}. "
                f"Registered engines: {list(self.registry)}"
            )
        return handler

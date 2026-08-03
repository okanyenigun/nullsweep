from typing import Type
from ..bases.handler import AHandler
from ..config import DataType, get_engine
from .pandas_engine.indicator import MissingIndicatorPandas
from .polars_engine.indicator import MissingIndicatorPolars


class MissingIndicatorFactory:
    """
    Factory class for creating MissingIndicator handlers based on the DataFrame engine.
    """

    def __init__(self):
        self.registry = {
            "pandas": MissingIndicatorPandas,
            "polars": MissingIndicatorPolars,
        }

    def get_handler(self, df: DataType) -> Type[AHandler]:
        """
        Get the appropriate handler class for generating missing value indicators based on the DataFrame engine.

        Args:
            df (DataType): The DataFrame for which to get the missing indicator handler.

        Raises:
            TypeError: If 'df' is None.
            NotImplementedError: If no handler is registered for the DataFrame engine.

        Returns:
            Type[AHandler]: The handler class for generating missing value indicators based on the DataFrame engine.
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

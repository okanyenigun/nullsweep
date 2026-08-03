from typing import Type
from ..bases.handler import AHandler
from ..config import DataType, get_engine
from .pandas_engine.column import ColumnDeleterPandas
from .polars_engine.column import ColumnDeleterPolars
from .pandas_engine.listwise import ListWiseDeleterPandas
from .polars_engine.listwise import ListWiseDeleterPolars


class ColumnDeleterFactory:
    """
    Factory class to create handlers for column deletion based on the DataFrame engine (pandas or polars).
    """

    def __init__(self):
        self.registry = {
            "pandas": ColumnDeleterPandas,
            "polars": ColumnDeleterPolars,
        }

    def get_handler(self, df: DataType) -> Type[AHandler]:
        """
        Get the appropriate handler class for column deletion based on the DataFrame engine.

        Args:
            df (DataType): The DataFrame for which to get the column deleter handler.

        Raises:
            TypeError: If 'df' is None.
            NotImplementedError: If no handler is registered for the DataFrame engine.

        Returns:
            Type[AHandler]: The handler class for column deletion based on the DataFrame engine.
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


class ListWiseDeleterFactory:
    """
    Factory class to create handlers for listwise deletion based on the DataFrame engine (pandas or polars).
    """

    def __init__(self):
        self.registry = {
            "pandas": ListWiseDeleterPandas,
            "polars": ListWiseDeleterPolars,
        }

    def get_handler(self, df: DataType) -> Type[AHandler]:
        """
        Get the appropriate handler class for listwise deletion based on the DataFrame engine.

        Args:
            df (DataType): The DataFrame for which to get the listwise deleter handler.

        Raises:
            TypeError: If 'df' is None.
            NotImplementedError: If no handler is registered for the DataFrame engine.

        Returns:
            Type[AHandler]: The handler class for listwise deletion based on the DataFrame engine.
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

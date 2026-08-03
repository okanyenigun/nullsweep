import polars as pl
from typing import Any, Dict, Iterable, Optional, Union
from .categorical import SingleCategoricalImputerPolars
from .continuous import SimpleImputerWrapperPolars
from .interpolate import LinearInterpolationImputerPolars
from .direction import DirectionFillImputerPolars
from ..pandas_engine.decision import SingleImputationStrategyDecider
from ....utils.structs import Structs


class SingleImputationPolars:
    """
    A class to handle single column imputation in a Polars DataFrame.
    """

    _VALID_STRATEGIES = frozenset(
        {
            "auto",
            "mean",
            "median",
            "most_frequent",
            "constant",
            "interpolate",
            "backfill",
            "forwardfill",
            "least_frequent",
        }
    )

    def __init__(
        self,
        impute_strategy: str,
        column: Optional[Union[Iterable, str]] = None,
        strategy_decider: Any = SingleImputationStrategyDecider,
        fill_value: Optional[Any] = None,
        strategy_params: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize the SingleImputationPolars instance.

        Args:
            impute_strategy (str): The imputation strategy to use.
            column (Optional[Union[Iterable, str]], optional): The column(s) to impute. Defaults to None.
            strategy_decider (Any, optional): The strategy decider class. Defaults to SingleImputationStrategyDecider.
            fill_value (Optional[Any], optional): The value to use for imputation when strategy is 'constant'. Defaults to None.
            strategy_params (Optional[Dict[str, Any]], optional): Additional parameters for the strategy. Defaults to None.

        Raises:
            TypeError: If 'impute_strategy' is not a string.
            ValueError: If 'impute_strategy' is not a valid strategy.
            TypeError: If 'strategy_params' is not a dict or None.
            TypeError: If 'strategy_decider' is not callable.
        """
        if not isinstance(impute_strategy, str):
            raise TypeError("`impute_strategy` must be a string.")
        if impute_strategy not in self._VALID_STRATEGIES:
            raise ValueError(
                f"`impute_strategy` must be one of {sorted(self._VALID_STRATEGIES)}, "
                f"got '{impute_strategy}'."
            )
        if strategy_params is not None and not isinstance(strategy_params, dict):
            raise TypeError("`strategy_params` must be a dict or None.")
        if not callable(strategy_decider):
            raise TypeError("`strategy_decider` must be callable.")

        self.column = column
        self.target_columns = None
        self.impute_strategy = impute_strategy
        self.fill_value = fill_value
        self.strategy_params = dict(strategy_params or {})
        allow_ordered_interpolation = self.strategy_params.pop(
            "allow_ordered_interpolation", False
        )
        detect_numeric_categorical = self.strategy_params.pop(
            "detect_numeric_categorical", True
        )
        self.imputers = {}
        self._decider = strategy_decider(
            allow_ordered_interpolation=allow_ordered_interpolation,
            detect_numeric_categorical=detect_numeric_categorical,
        )
        self._imputers = {
            "continuous": {
                "mean": SimpleImputerWrapperPolars,
                "median": SimpleImputerWrapperPolars,
                "most_frequent": SimpleImputerWrapperPolars,
                "constant": SimpleImputerWrapperPolars,
                "interpolate": LinearInterpolationImputerPolars,
                "backfill": DirectionFillImputerPolars,
                "forwardfill": DirectionFillImputerPolars,
            },
            "categorical": {
                "most_frequent": SingleCategoricalImputerPolars,
                "constant": SingleCategoricalImputerPolars,
                "least_frequent": SingleCategoricalImputerPolars,
                "backfill": DirectionFillImputerPolars,
                "forwardfill": DirectionFillImputerPolars,
            },
            "date": {
                "interpolate": LinearInterpolationImputerPolars,
                "backfill": DirectionFillImputerPolars,
                "forwardfill": DirectionFillImputerPolars,
            },
        }

    def fit(self, df: pl.DataFrame) -> "SingleImputationPolars":
        """
        Fit the SingleImputationPolars instance to the DataFrame.

        Args:
            df (pl.DataFrame): The DataFrame to fit the SingleImputationPolars instance to.

        Raises:
            TypeError: If 'df' is not a Polars DataFrame.

        Returns:
            SingleImputationPolars: The fitted SingleImputationPolars instance.
        """
        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__}.")
        self.target_columns = self._determine_columns(df)
        for col in self.target_columns:
            strategy = self.impute_strategy
            if strategy == "auto" or strategy is None:
                strategy = self._decider.decide_imputation_strategy(df[col])

            self._fix_strategy_params(col, strategy)

            # Set and fit the imputer for the column
            self._set_imputer(df, col)
            self.imputers[col].fit(df)

        return self

    def transform(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Transform the DataFrame by imputing missing values in the specified columns.

        Args:
            df (pl.DataFrame): The DataFrame to transform.

        Raises:
            TypeError: If 'df' is not a Polars DataFrame.
            RuntimeError: If the imputer has not been fitted yet.

        Returns:
            pl.DataFrame: The transformed Polars DataFrame with the specified columns imputed.
        """
        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__}.")
        if not self.imputers:
            raise RuntimeError(
                "This SingleImputationWrapper instance is not fitted yet. "
                "Call 'fit' before calling 'transform'."
            )

        for col in self.target_columns:
            df = self.imputers[col].transform(df)

        return df

    def fit_transform(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Fit the SingleImputationPolars instance to the DataFrame and then transform it.

        Args:
            df (pl.DataFrame): The DataFrame to fit and transform.

        Returns:
            pl.DataFrame: The transformed Polars DataFrame with the specified columns imputed.
        """
        self.fit(df)
        return self.transform(df)

    def _determine_columns(self, df: pl.DataFrame) -> list:
        """
        Determine columns to impute based on the provided column parameter.
        """
        if self.column is None:
            # If column is None, select all columns with missing values
            columns_with_nulls = df.select(pl.all().is_null().any()).row(0)
            return [
                col for col, has_null in zip(df.columns, columns_with_nulls) if has_null
            ]
        elif isinstance(self.column, str):
            # Single column provided as a string
            if self.column not in df.columns:
                raise ValueError(f"Column '{self.column}' not found in the DataFrame.")
            return [self.column]
        elif isinstance(self.column, Iterable):
            # List of columns — raise on unknown columns, then filter to those with missing values
            unknown = [col for col in self.column if col not in df.columns]
            if unknown:
                raise ValueError(f"Columns not found in the DataFrame: {unknown}")
            missing_columns = [
                col
                for col in self.column
                if df.select(pl.col(col).is_null().any()).row(0)[0]
            ]
            if not missing_columns:
                raise ValueError("None of the specified columns have missing values.")
            return missing_columns
        else:
            raise ValueError(
                "Invalid column type. Must be None, a string, or an iterable of column names."
            )

    def _fix_strategy_params(self, column: str, strategy: str):
        """
        Prepare strategy-specific parameters for the given column and strategy.
        """
        # Ensure strategy and column are set
        self.strategy_params["strategy"] = strategy
        self.strategy_params["column"] = column

        # Add fill_value if specified
        if self.fill_value is not None:
            self.strategy_params["fill_value"] = self.fill_value

        return

    def _set_imputer(self, df: pl.DataFrame, column: str):
        """
        Set the appropriate imputer for the given column.
        """
        series = df[column]
        feature_type = Structs.detect_series_type_polars(series)
        strategy = self.strategy_params.get("strategy")

        imputer = self._imputers.get(feature_type, {}).get(strategy)
        if imputer is None:
            raise ValueError(
                f"Invalid imputation strategy '{strategy}'. For {feature_type} type of features, "
                f"the strategy must be one of: {list(self._imputers[feature_type].keys())}"
            )

        # Initialize the imputer for this column
        self.imputers[column] = imputer(**self.strategy_params)
        return

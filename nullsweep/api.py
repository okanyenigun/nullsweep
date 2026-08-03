import warnings
import pandas as pd
from copy import deepcopy
from typing import Any, Dict, Tuple, Optional, Iterable, Union, Literal
from .config import DataType
from .transformer import NullSweepImputer


def detect_global_pattern(df: DataType) -> Tuple[str, Dict[str, Any]]:
    """
    Detects the global pattern of missing data in the DataFrame.

    Args:
        df (DataType): The DataFrame containing the data.

    Returns:
        Tuple[str, Dict[str, Any]]: A tuple containing the detected pattern and the detailed result. Possible patterns include "univariate", "monotone", and "non-monotone". The details dictionary contains additional information about the detected pattern.


    Raises:
        TypeError: If the input 'df' is not a DataType.
        ValueError: If the input DataFrame is empty.
    """
    if df is None:
        raise TypeError("'df' must not be None.")
    from .patterns.df import DatasetPatternManager

    manager = DatasetPatternManager()
    pattern, data = manager.detect_pattern(df)
    return pattern, data


def detect_feature_pattern(
    df: DataType,
    feature_name: str,
    include_categorical: bool = True,
    multivariate: bool = False,
    p_value_threshold: float = 0.05,
    pseudo_r_squared_threshold: float = 0.2,
    run_mcar_test: bool = True,
    alpha: float = 0.05,
) -> Tuple[str, Dict[str, Any]]:
    """
    Classify the missingness of a feature as MAR, MCAR-consistent, or undetermined.

    The feature's missingness indicator is screened against the other columns
    with logistic regression (the MAR screen). If no MAR evidence is found and
    ``run_mcar_test`` is enabled, Little's MCAR test is run on the dataset's
    numeric columns to distinguish "consistent with MCAR" from "undetermined".

    Args:
        df (DataType): The DataFrame containing the data.
        feature_name (str): The feature/column to check for patterns.
        include_categorical (bool): Include non-numeric predictors in the MAR
            screen by one-hot encoding them. Defaults to True.
        multivariate (bool): Fit a single joint logistic model over all
            predictors instead of one marginal model per predictor. This can
            catch confounded MAR relationships that marginal screens miss.
            Defaults to False.
        p_value_threshold (float): Significance level for predictor coefficients
            and the likelihood-ratio test. In marginal mode it is
            Bonferroni-corrected by the number of candidate predictors.
            Defaults to 0.05.
        pseudo_r_squared_threshold (float): Minimum McFadden pseudo R-squared for
            a model to count as a meaningful fit. This is a deliberately strong
            gate that reduces false positives but can suppress weak-but-real MAR
            signals; lower it to increase sensitivity. Defaults to 0.2.
        run_mcar_test (bool): Run Little's MCAR test when no MAR evidence is
            found. Defaults to True.
        alpha (float): Significance level for Little's MCAR test. Defaults to 0.05.

    Returns:
        Tuple[str, Dict[str, Any]]: ``(label, details)``. ``label`` is one of:
            - ``"MAR_evidence"``: the screen found an observed predictor
              association.
            - ``"MCAR_consistent"``: no MAR evidence and Little's test failed to
              reject MCAR (this does not *prove* MCAR).
            - ``"undetermined"``: no MAR evidence and MCAR was rejected or could
              not be tested (could be MNAR, or confounded/insufficient data).
          ``details`` contains ``mar_predictors`` (per-predictor evidence map)
          and, when run, ``mcar_test`` (Little's test results).

    Raises:
        TypeError: If the input 'df' is not a DataType.
        ValueError: If the specified feature is not found in the DataFrame columns.
    """

    if df is None:
        raise TypeError("'df' must not be None.")
    if feature_name is None:
        raise TypeError("'feature_name' must not be None.")
    if not isinstance(feature_name, str):
        raise TypeError(
            f"'feature_name' must be a string, got {type(feature_name).__name__}."
        )
    if not feature_name.strip():
        raise ValueError("'feature_name' must not be an empty string.")
    if isinstance(p_value_threshold, bool) or not isinstance(
        p_value_threshold, (int, float)
    ):
        raise TypeError(
            "'p_value_threshold' must be a number, "
            f"got {type(p_value_threshold).__name__}."
        )
    if not (0 < p_value_threshold < 1):
        raise ValueError(
            f"'p_value_threshold' must be in (0, 1), got {p_value_threshold}."
        )
    if isinstance(pseudo_r_squared_threshold, bool) or not isinstance(
        pseudo_r_squared_threshold, (int, float)
    ):
        raise TypeError(
            "'pseudo_r_squared_threshold' must be a number, "
            f"got {type(pseudo_r_squared_threshold).__name__}."
        )
    if not (0 <= pseudo_r_squared_threshold < 1):
        raise ValueError(
            "'pseudo_r_squared_threshold' must be in [0, 1), "
            f"got {pseudo_r_squared_threshold}."
        )
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)):
        raise TypeError(f"'alpha' must be a number, got {type(alpha).__name__}.")
    if not (0 < alpha < 1):
        raise ValueError(f"'alpha' must be in (0, 1), got {alpha}.")

    from .patterns.feature import FeaturePatternManager

    manager = FeaturePatternManager()
    mar_label, mar_data = manager.detect_pattern(
        df,
        feature_name,
        include_categorical=include_categorical,
        multivariate=multivariate,
        p_value_threshold=p_value_threshold,
        pseudo_r_squared_threshold=pseudo_r_squared_threshold,
    )

    details: Dict[str, Any] = {"mar_predictors": mar_data}

    if mar_label == "MAR_evidence":
        return "MAR_evidence", details

    if run_mcar_test:
        from .patterns.mcar.little import little_mcar_test

        mcar = little_mcar_test(df, alpha=alpha)
        details["mcar_test"] = mcar
        if mcar.get("applicable") and mcar.get("reject_mcar") is False:
            return "MCAR_consistent", details

    return "undetermined", details


def impute_nulls(
    df: DataType,
    column: Optional[Union[Iterable, str]] = None,
    strategy: str = "auto",
    fill_value: Optional[Any] = None,
    strategy_params: Optional[Dict[str, Any]] = None,
    in_place: bool = False,
    **kwargs,
) -> pd.DataFrame:
    """
    Impute missing values in a DataFrame using a specified strategy or an automated decision-making process.

    This function provides a unified interface for handling missing values across a DataFrame.
    It dynamically routes to the appropriate imputation handler based on the provided strategy and column type.
    It supports a wide variety of imputation techniques, including statistical, directional, categorical,
    and interpolation-based methods.

    Args:
        df (DataType):
            The input pandas DataFrame to process.
        column (Optional[Union[Iterable, str]]):
            The target column(s) to apply the imputation on. Can be a single column name (str),
            a list of column names (Iterable), or None. If None, all columns with missing values
            are considered.
        strategy (str):
            The imputation strategy to use. Supports a variety of strategies, including:
            - For continuous features: "mean", "median", "most_frequent", "constant",
              "interpolate", "backfill", "forwardfill".
            - For categorical features: "most_frequent", "least_frequent", "constant",
              "backfill", "forwardfill".
            - For date features: "interpolate", "backfill"
            - "auto": Automatically decides the best strategy based on the data.
        fill_value (Optional[Any]):
            The value to use for imputation when the strategy is "constant".
        strategy_params (Optional[Dict[str, Any]]):
            Additional parameters to configure the imputation strategy. Examples include
            interpolation methods for "interpolate" or estimator parameters for regression-based
            strategies.
        in_place (bool):
            Whether to modify the input DataFrame in place. If ``True`` (pandas
            only), the passed DataFrame object is mutated to hold the result —
            including added columns (``flag``), dropped columns
            (``delete_column``), and dropped rows (``listwise``) — and the same
            object is returned. If ``False`` (the default), the input is left
            untouched and a new DataFrame is returned. Polars DataFrames are
            immutable, so ``in_place=True`` warns and returns a new frame.
        **kwargs:
            Additional arguments for the underlying imputation handlers. This may include
            handler-specific parameters or deprecated arguments (e.g., `feature`).

    Returns:
        pd.DataFrame:
            A DataFrame with missing values imputed according to the specified
            strategy. When ``in_place=False`` (default) this is a new DataFrame
            and the input ``df`` is left unchanged; when ``in_place=True`` it is
            the same (mutated) pandas object that was passed in.

    Raises:
        TypeError: If `df` is not a DataType.
        ValueError: If `df` is empty or if no columns contain missing values.
        RuntimeError: If no suitable handler is found for the specified strategy or column type.

    Notes:
        - If `column` is None, the function will identify all columns with missing values
          and apply the imputation strategy to them.
        - The "auto" strategy leverages the `SingleImputationStrategyDecider` to select
          the most appropriate imputation method dynamically.
        - With ``in_place=False`` (default) the input DataFrame is never mutated;
          a new imputed DataFrame is returned. To reuse learned fill statistics
          across a train/test split without leakage, use ``NullSweepImputer``
          (separate ``fit``/``transform``) instead of this one-shot function.
        - If the deprecated `feature` argument is provided, it will be treated as `column`
          with a warning.

    Examples:
        Basic usage with a single column:
        >>> df = pd.DataFrame({'A': [1, None, 3], 'B': [4, None, 6]})
        >>> impute_nulls(df, column='A', strategy='mean')

        Imputation with multiple columns:
        >>> impute_nulls(df, column=['A', 'B'], strategy='most_frequent')

        Using a constant fill value:
        >>> impute_nulls(df, column='A', strategy='constant', fill_value=0)

        Automatic strategy selection:
        >>> impute_nulls(df, strategy='auto')

        The original is left untouched; capture the return value:
        >>> imputed = impute_nulls(df, column='A', strategy='mean')
    """

    if "feature" in kwargs:
        warnings.warn(
            "The 'feature' argument is deprecated. Please use 'column' instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        feature = kwargs.pop("feature")
        column = column if column else feature

    if "feature_name" in kwargs:
        warnings.warn(
            "The 'feature_name' argument is deprecated. Please use 'column' instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        feature_name = kwargs.pop("feature_name")
        column = column if column else feature_name

    if df is None:
        raise TypeError("'df' must not be None.")
    if not isinstance(strategy, str):
        raise TypeError(f"'strategy' must be a string, got {type(strategy).__name__}.")
    if not strategy.strip():
        raise ValueError("'strategy' must not be an empty string.")
    if strategy_params is not None and not isinstance(strategy_params, dict):
        raise TypeError(
            f"'strategy_params' must be a dict or None, "
            f"got {type(strategy_params).__name__}."
        )
    if not isinstance(in_place, bool):
        raise TypeError(f"'in_place' must be a bool, got {type(in_place).__name__}.")

    from .factory import ImputeFactory

    factory = ImputeFactory()
    operator = factory.create_imputer(
        strategy, df, column, fill_value, strategy_params, **kwargs
    )

    if in_place:
        if isinstance(df, pd.DataFrame):
            result = operator.fit_transform(deepcopy(df))
            return _apply_in_place(df, result)
        warnings.warn(
            "in_place=True is not supported for Polars DataFrames (immutable); "
            "returning a new DataFrame instead.",
            UserWarning,
            stacklevel=2,
        )

    return operator.fit_transform(deepcopy(df))


def _apply_in_place(original: pd.DataFrame, result: pd.DataFrame) -> pd.DataFrame:
    """
    Mutate ``original`` in place so it holds ``result``'s contents, then return it.

    Reconciles ``original`` to ``result`` on their (index, column) labels so that
    ``in_place=True`` is honored uniformly across strategies: value fills, added
    indicator columns (``flag``), dropped columns (``delete_column``), and dropped
    rows (``listwise``). All handlers preserve the DataFrame index, so surviving
    rows/columns align by label.
    """
    removed_rows = original.index.difference(result.index)
    if len(removed_rows) > 0:
        original.drop(index=removed_rows, inplace=True)

    removed_cols = [c for c in original.columns if c not in result.columns]
    if removed_cols:
        original.drop(columns=removed_cols, inplace=True)

    # Overwrite existing columns and append new ones, in result's column order.
    for col in result.columns:
        original[col] = result[col]

    return original


def plot_missing_values(
    df: pd.DataFrame,
    plot_type: Literal[
        "heatmap",
        "correlation",
        "percentage",
        "matrix",
        "dendogram",
        "dendrogram",
        "upset_plot",
        "pair",
        "wordcloud",
        "histogram",
    ],
    **kwargs,
) -> Any:
    """
    Visualize missing values in a DataFrame using various plot types.

    This function provides an interface to visualize missing data in a DataFrame through a variety of customizable plots,
    including heatmaps, correlation maps, bar charts, and more. Each plot type highlights missing data patterns to
    facilitate understanding and decision-making regarding data cleaning and preprocessing.

    Args:
        df (pd.DataFrame):
            The input DataFrame containing the data to analyze for missing values.
        plot_type (Literal):
            The type of plot to generate. Options include:

            - 'heatmap': Visualize missing data using a heatmap.
            - 'correlation': Show correlations between missing data in different columns.
            - 'percentage': Display the percentage of missing values per column as a bar chart.
            - 'matrix': Visualize the missing data structure with a matrix plot.
            - 'dendrogram': Use a dendrogram to highlight clustering of missingness patterns.
              The misspelled alias 'dendogram' is kept for backward compatibility.
            - 'upset_plot': Display intersections of missing data patterns as an upset plot.
            - 'pair': Create a pair plot that incorporates missing data patterns.
            - 'wordcloud': Visualize missing data proportions as a word cloud of column names.
            - 'histogram': Plot a histogram of the number of missing values per row.
        **kwargs:
            Additional keyword arguments to pass to the underlying plot function,
            such as `figsize`, `cmap`, `title`, `color`, or plot-library-specific options.

    Raises:
        ValueError: If an invalid plot_type is provided.

    Returns:
        matplotlib.figure.Figure

    Examples:
        >>> plot_missing_values(df, plot_type='heatmap')
        >>> plot_missing_values(df, plot_type='percentage')
    """

    if df is None:
        raise TypeError("'df' must not be None.")

    # matplotlib and the plotting stack are core dependencies, so these imports
    # are guaranteed to succeed; they are kept local only to avoid importing the
    # plotting stack on every `import nullsweep`.
    import matplotlib.pyplot as plt
    from .visualization.funcs import PLOT_FUNCTIONS

    if plot_type in PLOT_FUNCTIONS:
        fig = PLOT_FUNCTIONS[plot_type](df, **kwargs)
        plt.close(fig)
    else:
        raise ValueError(
            f"Invalid plot_type '{plot_type}'. Choose from {list(PLOT_FUNCTIONS.keys())}."
        )

    return fig

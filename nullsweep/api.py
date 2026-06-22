import warnings
import pandas as pd
from copy import deepcopy
from typing import Any, Dict, Tuple, Optional, Iterable, Union, Literal
from .config import DataType, get_dataframe_engine


GLOBAL_PATTERN_DETECTION_APPROACH = "coarse"
FEATURE_PATTERN_DETECT_APPROACH = "mar_based"
MAR_BASED_PATTERN_DETECT_METHOD = "logistic"


def _apply_result_in_place(target: pd.DataFrame, result: pd.DataFrame) -> None:
    """
    Mutate ``target`` so its contents match ``result``, in place.

    Used to honor ``in_place=True`` uniformly across strategies whose handlers
    return a new pandas DataFrame (e.g. ``knn``, ``mice``, ``regression``,
    ``flag``, ``listwise``, ``delete_column``) instead of mutating the input.
    Handles fills (same shape), added columns, dropped columns, and dropped
    rows. Columns are aligned by label, so the original index must be unique.
    """
    # Drop rows the result no longer contains (e.g. listwise deletion).
    obsolete_rows = target.index.difference(result.index, sort=False)
    if len(obsolete_rows):
        target.drop(index=list(obsolete_rows), inplace=True)

    # Drop columns the result no longer contains (e.g. delete_column).
    obsolete_cols = [col for col in target.columns if col not in result.columns]
    if obsolete_cols:
        target.drop(columns=obsolete_cols, inplace=True)

    # Upsert every result column. Existing columns keep their position (in-place
    # value updates); new columns (e.g. flag indicators) are appended in the
    # same order they appear in result.
    for col in result.columns:
        target[col] = result[col]


def detect_global_pattern(df: DataType) -> Tuple[str, Dict[str, Any]]:
    """
    Detects the global pattern of missing data in the DataFrame.

    Args:
        df (DataType): The DataFrame containing the data.

    Returns:
        Tuple[str, Dict[str, Any]]: A tuple containing the detected pattern and the detailed result.

    Raises:
        TypeError: If the input 'df' is not a DataType.
        ValueError: If the input DataFrame is empty.
    """
    get_dataframe_engine(df)

    from .patterns.df import DatasetPatternManager
    manager = DatasetPatternManager()
    pattern, data = manager.detect_pattern(GLOBAL_PATTERN_DETECTION_APPROACH, df)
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
    get_dataframe_engine(df)

    if feature_name not in df.columns:
        raise ValueError(f"The specified feature '{feature_name}' is not found in the DataFrame columns. Please provide a valid feature name.")

    from .patterns.feature import FeaturePatternManager
    from .patterns.mtype.mar_based import MAR_EVIDENCE, UNDETERMINED

    manager = FeaturePatternManager()
    mar_label, mar_data = manager.detect_pattern(
        FEATURE_PATTERN_DETECT_APPROACH,
        MAR_BASED_PATTERN_DETECT_METHOD,
        df,
        feature_name,
        include_categorical=include_categorical,
        multivariate=multivariate,
        p_value_threshold=p_value_threshold,
        pseudo_r_squared_threshold=pseudo_r_squared_threshold,
    )

    details: Dict[str, Any] = {"mar_predictors": mar_data}

    if mar_label == MAR_EVIDENCE:
        return MAR_EVIDENCE, details

    if run_mcar_test:
        from .patterns.mcar.little import little_mcar_test, MCAR_CONSISTENT
        mcar = little_mcar_test(df, alpha=alpha)
        details["mcar_test"] = mcar
        if mcar.get("applicable") and mcar.get("reject_mcar") is False:
            return MCAR_CONSISTENT, details

    return UNDETERMINED, details


def detect_mcar(df: DataType, alpha: float = 0.05) -> Tuple[str, Dict[str, Any]]:
    """
    Run Little's MCAR test on the numeric columns of the DataFrame.

    Args:
        df (DataType): A pandas or Polars DataFrame.
        alpha (float): Significance level for rejecting the MCAR null hypothesis.

    Returns:
        Tuple[str, Dict[str, Any]]: ``(label, details)`` where ``label`` is one
            of ``"MCAR_consistent"`` (failed to reject), ``"not_MCAR"``
            (rejected), or ``"undetermined"`` (could not be computed). ``details``
            holds the test statistic, degrees of freedom, p-value and metadata.
            Failing to reject MCAR does not prove MCAR.

    Raises:
        TypeError: If the input 'df' is not a supported DataFrame type.
    """
    get_dataframe_engine(df)

    from .patterns.mcar.little import little_mcar_test
    result = little_mcar_test(df, alpha=alpha)
    return result["label"], result


def impute_nulls(
        df: DataType, 
        column: Optional[Union[Iterable, str]] = None, 
        strategy: str = "auto",
        fill_value: Optional[Any] = None,
        strategy_params: Optional[Dict[str, Any]] = None,
        in_place: bool = False,
        **kwargs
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
            Whether to modify the input DataFrame in place. Defaults to False. If False,
            a copy of the DataFrame is created and returned. If True, the original pandas
            DataFrame is mutated in place for every strategy (including row/column deletion
            and flagging) and also returned. Polars DataFrames are immutable, so in_place
            is not supported for them: a new DataFrame is returned and a warning is issued.
        **kwargs: 
            Additional arguments for the underlying imputation handlers. This may include 
            handler-specific parameters or deprecated arguments (e.g., `feature`).

    Returns:
        pd.DataFrame: 
            The DataFrame with missing values imputed according to the specified strategy.

    Raises:
        TypeError: If `df` is not a DataType.
        ValueError: If `df` is empty or if no columns contain missing values.
        RuntimeError: If no suitable handler is found for the specified strategy or column type.

    Notes:
        - If `column` is None, the function will identify all columns with missing values 
          and apply the imputation strategy to them.
        - The "auto" strategy leverages the `SingleImputationStrategyDecider` to select 
          the most appropriate imputation method dynamically.
        - The "in_place" parameter determines whether the original DataFrame is modified 
          or a new DataFrame is returned.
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

        Working with a copy of the DataFrame:
        >>> df_copy = impute_nulls(df, column='A', strategy='mean', in_place=False)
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

    data_engine = get_dataframe_engine(df)

    from .router import ImputeFactory
    factory = ImputeFactory()
    operator = factory.create_imputer(strategy, data_engine, column, fill_value, strategy_params, **kwargs)

    if not in_place:
        return operator.fit_transform(deepcopy(df))

    if data_engine != "pandas":
        warnings.warn(
            "`in_place=True` is not supported for Polars DataFrames because they "
            "are immutable; a new DataFrame is returned instead. Assign the return "
            "value to capture the result.",
            stacklevel=2,
        )
        return operator.fit_transform(df)

    result = operator.fit_transform(df)
    if result is not df:
        _apply_result_in_place(df, result)

    return df


def plot_missing_values(
        df: pd.DataFrame,
        plot_type: Literal['heatmap', 'correlation', 'percentage', 'matrix', 'dendogram', 'dendrogram',
                           'upset_plot', 'pair', 'wordcloud', 'histogram'],
        **kwargs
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
    
    try:
        import matplotlib.pyplot as plt
        from .visualization.funcs import PLOT_FUNCTIONS
    except ImportError as exc:
        raise ImportError(
            "Missing-value visualization requires optional visualization dependencies. "
            "Install them with `pip install 'nullsweep[viz]'`."
        ) from exc

    if plot_type in PLOT_FUNCTIONS:
        fig = PLOT_FUNCTIONS[plot_type](df, **kwargs)
        plt.close(fig)
    else:
        raise ValueError(f"Invalid plot_type '{plot_type}'. Choose from {list(PLOT_FUNCTIONS.keys())}.")

    return fig

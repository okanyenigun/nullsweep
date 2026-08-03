import pandas as pd
import seaborn as sns
import missingno as msno
import matplotlib.pyplot as plt
from wordcloud import WordCloud
from upsetplot import plot as upsetplot
from upsetplot import from_indicators
from matplotlib.figure import Figure
from ..utils.decorators import to_pandas


FIGSIZE = (10, 6)


def _validate_df(df: pd.DataFrame) -> None:
    """Raise TypeError when *df* is not a usable pandas DataFrame."""
    if df is None:
        raise TypeError("'df' must not be None.")
    if not isinstance(df, pd.DataFrame):
        raise TypeError(f"Expected a pandas DataFrame, got {type(df).__name__}.")


def plot_heatmap(
    df: pd.DataFrame,
    figsize=FIGSIZE,
    cmap: str = "viridis",
    cbar: bool = False,
    title: str = "Missing Values Heatmap",
    **kwargs,
) -> Figure:
    """
    Plot a heatmap of missing values in the DataFrame.

    Args:
        df (pd.DataFrame): The DataFrame to plot the heatmap for.
        figsize (tuple, optional): The size of the figure. Defaults to FIGSIZE.
        cmap (str, optional): The colormap to use. Defaults to "viridis".
        cbar (bool, optional): Whether to display the color bar. Defaults to False.
        title (str, optional): The title of the heatmap. Defaults to "Missing Values Heatmap".

    Returns:
        Figure: The matplotlib Figure object containing the heatmap.
    """
    _validate_df(df)
    fig, ax = plt.subplots(figsize=figsize)
    sns.heatmap(df.isnull(), cbar=cbar, cmap=cmap, ax=ax, **kwargs)
    ax.set_title(title)
    return fig


@to_pandas
def plot_correlation(df: pd.DataFrame, figsize=FIGSIZE, **kwargs) -> Figure:
    """
    Plot a correlation heatmap of missing values in the DataFrame.

    Args:
        df (pd.DataFrame): The DataFrame to plot the correlation heatmap for.
        figsize (tuple, optional): The size of the figure. Defaults to FIGSIZE.

    Returns:
        Figure: The matplotlib Figure object containing the correlation heatmap.
    """
    _validate_df(df)
    ax = msno.heatmap(df, figsize=figsize, **kwargs)
    fig = ax.figure
    return fig


@to_pandas
def plot_percentage(
    df: pd.DataFrame,
    figsize=FIGSIZE,
    color: str = "skyblue",
    title: str = "Percentage of Missing Values by Column",
    xlabel: str = "Columns",
    ylabel: str = "% Missing",
    **kwargs,
) -> Figure:
    """
    Plot the percentage of missing values for each column in the DataFrame.

    Args:
        df (pd.DataFrame): The DataFrame to plot the percentage of missing values for.
        figsize (tuple, optional): The size of the figure. Defaults to FIGSIZE.
        color (str, optional): The color of the bars. Defaults to "skyblue".
        title (str, optional): The title of the plot. Defaults to "Percentage of Missing Values by Column".
        xlabel (str, optional): The label for the x-axis. Defaults to "Columns".
        ylabel (str, optional): The label for the y-axis. Defaults to "% Missing".

    Raises:
        ValueError: If the DataFrame is empty.

    Returns:
        Figure: The matplotlib Figure object containing the percentage plot.
    """
    _validate_df(df)
    if len(df) == 0:
        raise ValueError("'df' must contain at least one row.")
    missing_percentage = (df.isnull().sum() / len(df)) * 100
    fig, ax = plt.subplots(figsize=figsize)
    missing_percentage.sort_values(ascending=False).plot(
        kind="bar", color=color, ax=ax, **kwargs
    )
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    return fig


@to_pandas
def plot_matrix(df: pd.DataFrame, figsize=FIGSIZE, **kwargs) -> Figure:
    """
    Plot a matrix visualization of missing values in the DataFrame.

    Args:
        df (pd.DataFrame): The DataFrame to plot the matrix for.
        figsize (tuple, optional): The size of the figure. Defaults to FIGSIZE.

    Returns:
        Figure: The matplotlib Figure object containing the matrix visualization.
    """
    _validate_df(df)
    ax = msno.matrix(df, figsize=figsize, **kwargs)
    fig = ax.figure
    return fig


@to_pandas
def plot_dendrogram(df: pd.DataFrame, figsize=FIGSIZE, **kwargs) -> Figure:
    """
    Plot a dendrogram of missing values in the DataFrame.

    Args:
        df (pd.DataFrame): The DataFrame to plot the dendrogram for.
        figsize (tuple, optional): The size of the figure. Defaults to FIGSIZE.

    Returns:
        Figure: The matplotlib Figure object containing the dendrogram.
    """
    _validate_df(df)
    ax = msno.dendrogram(df, figsize=figsize, **kwargs)
    fig = ax.figure
    return fig


@to_pandas
def plot_upset_plot(df: pd.DataFrame, figsize=FIGSIZE, **kwargs) -> Figure:
    """
    Plot an upset plot of missing values in the DataFrame.

    Args:
        df (pd.DataFrame): The DataFrame to plot the upset plot for.
        figsize (tuple, optional): The size of the figure. Defaults to FIGSIZE.

    Returns:
        Figure: The matplotlib Figure object containing the upset plot.
    """
    _validate_df(df)
    df_missing = df.isnull().copy()
    upset_data = from_indicators(df_missing.columns, df_missing)
    fig = plt.figure(figsize=figsize)
    upsetplot(upset_data, fig=fig, **kwargs)
    return fig


@to_pandas
def plot_wordcloud(
    df: pd.DataFrame,
    figsize=FIGSIZE,
    width: int = 800,
    height: int = 400,
    background_color: str = "white",
    interpolation: str = "bilinear",
    title: str = "Missing Values Word Cloud",
    **kwargs,
) -> Figure:
    """
    Plot a word cloud of missing values in the DataFrame.

    Args:
        df (pd.DataFrame): The DataFrame to plot the word cloud for.
        figsize (tuple, optional): The size of the figure. Defaults to FIGSIZE.
        width (int, optional): The width of the word cloud. Defaults to 800.
        height (int, optional): The height of the word cloud. Defaults to 400.
        background_color (str, optional): The background color of the word cloud. Defaults to "white".
        interpolation (str, optional): The interpolation method for displaying the word cloud. Defaults to "bilinear".
        title (str, optional): The title of the plot. Defaults to "Missing Values Word Cloud".

    Raises:
        TypeError: If 'width' is not a positive integer.
        ValueError: If 'width' is not a positive integer.
        TypeError: If 'height' is not a positive integer.
        ValueError: If 'height' is not a positive integer.
        ValueError: If the DataFrame has no missing values.

    Returns:
        Figure: The matplotlib Figure object containing the word cloud.
    """
    _validate_df(df)
    if not isinstance(width, int) or isinstance(width, bool):
        raise TypeError(
            f"'width' must be a positive integer, got {type(width).__name__}."
        )
    if width <= 0:
        raise ValueError(f"'width' must be a positive integer, got {width}.")
    if not isinstance(height, int) or isinstance(height, bool):
        raise TypeError(
            f"'height' must be a positive integer, got {type(height).__name__}."
        )
    if height <= 0:
        raise ValueError(f"'height' must be a positive integer, got {height}.")
    missing_dict = dict(zip(df.columns, df.isnull().sum()))
    if not any(missing_dict.values()):
        raise ValueError(
            "DataFrame has no missing values; cannot generate a word cloud."
        )
    wordcloud = WordCloud(
        width=width, height=height, background_color=background_color, **kwargs
    ).generate_from_frequencies(missing_dict)
    fig, ax = plt.subplots(figsize=figsize)
    ax.imshow(wordcloud, interpolation=interpolation)
    ax.axis("off")
    ax.set_title(title)
    return fig


@to_pandas
def plot_pair(
    df: pd.DataFrame, missing_column: str = "missing", hue: str = None, **kwargs
) -> Figure:
    """
    Plot a pairplot of the DataFrame, highlighting rows with missing values.

    Args:
        df (pd.DataFrame): The DataFrame to plot the pairplot for.
        missing_column (str, optional): The column name to indicate missing values. Defaults to "missing".
        hue (str, optional): The column name to use for color encoding. Defaults to None.

    Returns:
        Figure: The matplotlib Figure object containing the pairplot.
    """
    _validate_df(df)
    df = df.copy()
    df[missing_column] = df.isnull().any(axis=1)
    hue = hue or missing_column
    g = sns.pairplot(df, hue=hue, **kwargs)
    return g.figure


@to_pandas
def plot_histogram(
    df: pd.DataFrame,
    figsize=FIGSIZE,
    bins: int = 20,
    color: str = "orange",
    edgecolor: str = "black",
    title: str = "Histogram of Missing Values per Row",
    xlabel: str = "Number of Missing Values",
    ylabel: str = "Frequency",
    **kwargs,
) -> Figure:
    """
    Plot a histogram of the number of missing values per row in the DataFrame.

    Args:
        df (pd.DataFrame): The DataFrame to plot the histogram for.
        figsize (tuple, optional): The size of the figure. Defaults to FIGSIZE.
        bins (int, optional): The number of bins for the histogram. Defaults to 20.
        color (str, optional): The color of the bars. Defaults to "orange".
        edgecolor (str, optional): The color of the bar edges. Defaults to "black".
        title (str, optional): The title of the plot. Defaults to "Histogram of Missing Values per Row".
        xlabel (str, optional): The label for the x-axis. Defaults to "Number of Missing Values".
        ylabel (str, optional): The label for the y-axis. Defaults to "Frequency".

    Raises:
        TypeError: If 'bins' is not an integer.
        ValueError: If 'bins' is not a positive integer.

    Returns:
        Figure: The matplotlib Figure object containing the histogram.
    """
    _validate_df(df)
    if not isinstance(bins, int) or isinstance(bins, bool):
        raise TypeError(f"'bins' must be an integer, got {type(bins).__name__}.")
    if bins <= 0:
        raise ValueError(f"'bins' must be a positive integer, got {bins}.")
    fig, ax = plt.subplots(figsize=figsize)
    df.isnull().sum(axis=1).plot(
        kind="hist", bins=bins, color=color, edgecolor=edgecolor, ax=ax, **kwargs
    )
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    return fig


PLOT_FUNCTIONS = {
    "heatmap": plot_heatmap,
    "correlation": plot_correlation,
    "percentage": plot_percentage,
    "matrix": plot_matrix,
    "dendogram": plot_dendrogram,
    "dendrogram": plot_dendrogram,
    "upset_plot": plot_upset_plot,
    "pair": plot_pair,
    "wordcloud": plot_wordcloud,
    "histogram": plot_histogram,
}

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

@to_pandas
def plot_heatmap(
    df: pd.DataFrame,
    figsize=FIGSIZE,
    cmap: str = "viridis",
    cbar: bool = False,
    title: str = "Missing Values Heatmap",
    **kwargs
) -> Figure:
    fig, ax = plt.subplots(figsize=figsize)
    sns.heatmap(df.isnull(), cbar=cbar, cmap=cmap, ax=ax, **kwargs)
    ax.set_title(title)
    return fig

@to_pandas
def plot_correlation(df: pd.DataFrame, figsize=FIGSIZE, **kwargs) -> Figure:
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
    **kwargs
) -> Figure:
    missing_percentage = (df.isnull().sum() / len(df)) * 100
    fig, ax = plt.subplots(figsize=figsize)
    missing_percentage.sort_values(ascending=False).plot(
        kind='bar',
        color=color,
        ax=ax,
        **kwargs
    )
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    return fig

@to_pandas
def plot_matrix(df: pd.DataFrame, figsize=FIGSIZE, **kwargs) -> Figure:
    ax = msno.matrix(df, figsize=figsize, **kwargs)
    fig = ax.figure
    return fig

@to_pandas
def plot_dendrogram(df: pd.DataFrame, figsize=FIGSIZE, **kwargs) -> Figure:
    ax = msno.dendrogram(df, figsize=figsize, **kwargs)
    fig = ax.figure
    return fig

@to_pandas
def plot_upset_plot(df: pd.DataFrame, figsize=FIGSIZE, **kwargs) -> Figure:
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
    **kwargs
) -> Figure:
    missing_dict = dict(zip(df.columns, df.isnull().sum()))
    wordcloud = WordCloud(
        width=width,
        height=height,
        background_color=background_color,
        **kwargs
    ).generate_from_frequencies(missing_dict)
    fig, ax = plt.subplots(figsize=figsize)
    ax.imshow(wordcloud, interpolation=interpolation)
    ax.axis("off")
    ax.set_title(title)
    return fig

@to_pandas
def plot_pair(
    df: pd.DataFrame,
    missing_column: str = "missing",
    hue: str = None,
    **kwargs
) -> Figure:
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
    **kwargs
) -> Figure:
    fig, ax = plt.subplots(figsize=figsize)
    df.isnull().sum(axis=1).plot(
        kind='hist',
        bins=bins,
        color=color,
        edgecolor=edgecolor,
        ax=ax,
        **kwargs
    )
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    return fig


PLOT_FUNCTIONS = {
    'heatmap': plot_heatmap,
    'correlation': plot_correlation,
    'percentage': plot_percentage,
    'matrix': plot_matrix,
    'dendogram': plot_dendrogram,
    'dendrogram': plot_dendrogram,
    'upset_plot': plot_upset_plot,
    'pair': plot_pair,
    'wordcloud': plot_wordcloud,
    'histogram': plot_histogram,
}

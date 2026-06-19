# NullSweep Project Review

Review date: 2026-06-19

Version reviewed: 0.6.0

## Project Summary

NullSweep is a Python package for detecting, visualizing, and handling missing data in dataframe-like datasets. Its public API is exposed from `nullsweep/api.py` and re-exported by `nullsweep/__init__.py`.

The package currently covers these workflows:

- Global missing-data pattern detection through `detect_global_pattern`.
- Feature-level missingness classification through `detect_feature_pattern`.
- Missing-data handling through `impute_nulls`.
- Missing-data visualization through `plot_missing_values`.

The project started with pandas support and has since added Polars, Dask, and Spark implementations.

## Public API

### `detect_global_pattern(df)`

Detects coarse dataset-level missingness patterns. The current flow checks for:

1. A univariate missing pattern.
2. A monotone missing pattern.
3. A fallback `non-monotone` result.

The manager lives in `nullsweep/patterns/df.py`, and the shared detector contract lives in `nullsweep/patterns/monotone/base.py`.

### `detect_feature_pattern(df, feature_name)`

Classifies a feature as `MAR` or `MCAR` using the MAR-based detection manager in `nullsweep/patterns/feature.py`. The current configured method is logistic-regression based and is routed through `nullsweep/patterns/mtype/mar_based.py`.

### `impute_nulls(...)`

Routes missing-data handling to a strategy-specific factory through `nullsweep/router.py`.

Supported public strategies are:

- `delete_column`
- `listwise`
- `flag`
- `knn`
- `mice`
- `regression`
- `mean`
- `median`
- `most_frequent`
- `constant`
- `interpolate`
- `backfill`
- `forwardfill`
- `auto`

`in_place` defaults to `False` in the function signature, so the API copies non-Spark inputs by default.

### `plot_missing_values(df, plot_type)`

Provides missing-value visualizations through `nullsweep/visualization/funcs.py`.

Supported plot names are:

- `heatmap`
- `correlation`
- `percentage`
- `matrix`
- `dendogram`
- `upset_plot`
- `pair`
- `wordcloud`
- `histogram`

The current API returns the generated figure after closing it through Matplotlib.

## Architecture

The high-level shape is:

1. `nullsweep/api.py` validates inputs and exposes the user-facing functions.
2. `nullsweep/router.py` maps strategy names to factories.
3. Each factory selects an engine-specific handler based on `get_dataframe_engine`.
4. Handlers implement `fit`, `transform`, and usually `fit_transform`, following the `AHandler` interface in `nullsweep/bases/handler.py`.

The package is organized by feature area:

- `nullsweep/deletion`: column deletion and listwise row deletion.
- `nullsweep/flag`: missing-value indicator columns.
- `nullsweep/impute/single`: simple, categorical, directional, interpolation, and automatic single-column imputation.
- `nullsweep/impute/multi`: KNN, MICE, and regression-based multivariate imputation.
- `nullsweep/patterns`: dataset and feature missingness pattern detection.
- `nullsweep/visualization`: plotting helpers.
- `nullsweep/utils`: dataframe conversion decorators and small structural helpers.

## Engine Support

Pandas is the default and only required dataframe engine.

Polars, Dask, and Spark have engine-specific modules for several features and are loaded lazily when matching dataframe objects are used. Some multivariate paths reuse pandas-oriented handlers with conversion decorators, while regression has dedicated Dask and Spark implementations.

Optional engine installs are exposed through extras such as `nullsweep[polars]`, `nullsweep[dask]`, and `nullsweep[spark]`. Optional feature groups include `nullsweep[ml]`, `nullsweep[stats]`, and `nullsweep[viz]`.

## Packaging Configuration

Project metadata, runtime dependencies, optional extras, package discovery, and pytest defaults now live in `pyproject.toml`.

`setup.py` is kept as a minimal compatibility shim for tooling that still expects the file to exist. Dependency resolution is reproducible through the committed `uv.lock` file.

The default install depends on pandas only. Optional groups remain available through extras such as `polars`, `dask`, `spark`, `ml`, `stats`, `viz`, `all`, `test`, and `dev`.

## Verification Notes

Commands run during review after the optional-backend change:

```bash
uv run python -c "import pandas as pd; import nullsweep as ns; df = pd.DataFrame({'a':[1, None, 3]}); print(ns.impute_nulls(df, column='a', strategy='mean'))"
```

Result: passed.

```bash
uv run python -m compileall nullsweep
```

Result: passed.

```bash
uv lock --check
```

Result: passed.

```bash
uv run --extra dev python -m build --sdist --wheel
```

Result: passed.

```bash
uv run pytest
```

Result: test collection still fails because some tests target old module/class names and stats tests now require the optional `stats` extra.

## Critiques and Improvement Ideas

### Refresh the test suite against current names

Several tests reference names that no longer exist in the source tree, including:

- `SingleImputationManager`
- `LinearInterpolationImputer`
- `nullsweep.patterns.monotone.service.DataFramePatternDetector`
- `nullsweep.patterns.mar.logistic_regression.MARLogisticRegression`
- `MARLogisticRegression` from `nullsweep.patterns.mtype.mar_based`

Reasoning: stale imports stop pytest before behavior can be tested. Updating the tests to current classes such as `SingleImputer`, `LinearInterpolationImputerPandas`, `PandasDFPatternDetector`, and `MarLRPandas` would restore useful regression coverage.

### Decide whether `least_frequent` is public

The single-imputation managers support `least_frequent` for categorical data, and the README documents it, but `nullsweep/router.py` does not expose it as a public strategy.

Reasoning: users following the README through `impute_nulls(strategy="least_frequent")` will hit an unsupported-strategy error. Either the router should expose the strategy or the docs should remove it.

### Avoid plotting side effects

`plot_pair` adds a `missing` column directly to the dataframe it receives when that input is already pandas.

Reasoning: plotting helpers are usually expected to be read-only. Copying before adding helper columns would prevent surprising changes to a user's dataframe.

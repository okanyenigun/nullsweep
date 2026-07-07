# CHANGELOG

All notable changes to this project will be documented in this file.

## Unreleased

### Added

- Little's MCAR test, exposed as `detect_mcar(df)` and used by `detect_feature_pattern`, which now reports a three-way label: `MAR_evidence`, `MCAR_consistent`, or `undetermined`.
- The MAR screen now includes categorical predictors (one-hot encoded) in addition to numeric ones, controllable via `include_categorical`.
- A `multivariate` option for `detect_feature_pattern` that fits a single joint logistic model over all predictors to catch confounded MAR relationships.
- `detect_feature_pattern` now forwards `p_value_threshold` and `pseudo_r_squared_threshold`; the (deliberately strong) pseudo R-squared gate is documented and tunable.

### Changed

- `detect_feature_pattern` now returns details as `{"mar_predictors": ..., "mcar_test": ...}` instead of a bare predictor map.
- `impute_nulls` honors `in_place=True` uniformly across all strategies for pandas; Polars (immutable) warns and returns a new frame.
- Unknown keyword arguments passed to `impute_nulls` now raise a `UserWarning` instead of being silently dropped.
- The `auto` imputation strategy detects integer/boolean-coded categorical columns and imputes them with `most_frequent` instead of mean/median.
- Deprecated `feature`/`feature_name` arguments now emit a `DeprecationWarning` (previously printed).
- Monotone-pattern detection is now vectorized (a single numpy boolean matrix product instead of an O(N²) Python loop), greatly speeding up wide DataFrames; the Polars engine no longer issues N² separate queries.
- `fit` no longer overwrites the user's `column`/`columns` argument; resolved columns are stored in a separate `target_columns` attribute, so re-fitting the same handler on a different frame re-resolves correctly.
- `DataType` is now `Union[pd.DataFrame, "pl.DataFrame"]` (was `Any`), giving the public API a real pandas-or-polars type without requiring Polars at import time.

### Dependencies

- NullSweep is now a single, batteries-included install: pandas, Polars, the ML (`scikit-learn`), statistics (`numpy`/`scipy`/`statsmodels`), and visualization (`matplotlib`/`seaborn`/`missingno`/`upsetplot`/`wordcloud`) stacks are all core dependencies (compatible ranges). The per-feature `polars`/`ml`/`stats`/`viz`/`all` extras have been removed; only a `dev` extra (test/build/publish tooling) remains.

### Removed

- Removed Dask and PySpark dataframe support. NullSweep now supports pandas and Polars, both installed by default.
- Removed the optional-dependency extras (`polars`, `ml`, `stats`, `viz`, `all`); their libraries are now always installed.

## [0.6.0] - 2025-08-09

### Added

- Compatibility with spark dataframes.

## [0.5.0] - 2025-04-25

### Added

- Compatibility with dask dataframes.

## [0.4.0] - 2025-02-25

### Added

- Compatibility with polars dataframes.

## [0.3.0] - 2025-01-22

### Added

- A visualization module has been added, including the plot_missing_values function in the API.

- The following packages have been added as dependencies: seaborn==0.13.2, missingno==0.5.2, upsetplot==0.9.0, wordcloud==1.9.4

## [0.2.0] - 2024-12-03

### Added

- Column-wise and list-wise removal of missing values, flagging for missing data indication, and multiple imputation methods, including KNN, MICE, and regression-based handlers, have been integrated into the imputation process.

### Changed

- In the API, the internals of the impute_nulls function have been updated. A Router function is now implemented to determine and delegate to the appropriate imputation class.

- The AHandler class serves as the abstract base class for all imputer classes.

### Deprecated

- The feature argument in the impute_nulls function has been deprecated and replaced with the column argument.

## [0.1.0] - 2024-08-28

### Added

- Simple imputation module has been added to the package.

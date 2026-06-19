# NullSweep Methodology Review

Review date: 2026-06-19

Version reviewed: 0.6.0

## Scope

This review focuses on whether the package's approaches and methods match their public names and documented behavior. It does not repeat the general architecture review in `docs/project_review.md` except where architecture affects method correctness.

## Overall Assessment

NullSweep has a clear, useful API shape: detect missingness structure, classify feature-level missingness, visualize missing data, and apply handling strategies through a common router. The pandas-first packaging and lazy optional backends are also a good direction for a data-cleaning library.

The main improvement area is methodological precision. Several implementations are useful building blocks, but their current public labels can be stronger than what the code actually establishes. The most important examples are monotone pattern detection, MAR/MCAR classification, and multivariate imputation methods that sometimes use only the target columns.

## Findings and Improvement Ideas

### Global monotone detection false-positive risk was addressed

Source: `nullsweep/patterns/monotone/pandas_engine.py:36`, `nullsweep/patterns/monotone/polars_engine.py:49`, `nullsweep/patterns/monotone/dask_engine.py:53`, `nullsweep/patterns/monotone/spark_engine.py:109`

Status: fixed in the current working tree.

The monotone detectors now keep the pairwise implication matrix as diagnostic output, but the returned boolean is based on a dataset-level check. Incomplete columns are sorted by missing count, then each adjacent missingness set in that ordering must be nested.

Reasoning: a dataset-level monotone missingness pattern requires a single column ordering where missingness sets are nested across all incomplete columns. Finding one compatible pair is not enough. For example, missing sets `{row1}`, `{row1,row2}`, and `{row3}` contain one nested pair, but the full set of columns is not globally monotone.

Regression coverage was added in `tests/test_pattern_monotone_service.py` for a dataframe with one nested pair plus a third incompatible missingness column.

### MAR/MCAR labels are stronger than the method can prove

Source: `nullsweep/patterns/mtype/mar_based.py:54`, `nullsweep/patterns/mtype/mar_based.py:56`, `nullsweep/patterns/mar/pandas_lr.py:9`, `nullsweep/patterns/mar/pandas_lr.py:12`, `nullsweep/patterns/mar/base.py:73`, `nullsweep/patterns/mar/base.py:91`

Feature-level detection returns `MAR` when any logistic association is detected and `MCAR` otherwise. The detector only screens observed numeric candidate predictors one at a time.

Reasoning: logistic association between a missingness indicator and observed predictors can provide evidence consistent with MAR, but lack of such evidence does not prove MCAR. MNAR cannot be ruled out from observed predictors alone. The implementation also uses L1-regularized logistic regression and then reads p-values, pseudo R-squared, and likelihood-ratio p-values from that result; those diagnostics are less straightforward after penalized fitting. Multiple candidate predictors are tested without correction.

Improvement idea: rename the result semantics to something like `MAR_evidence` / `no_detected_MAR_evidence`, or return `undetermined` instead of `MCAR` when no association is found. If the public API must classify `MCAR`, consider a dedicated MCAR test and document its assumptions. For MAR screening, consider multi-predictor models, categorical encoding, multiple-testing correction, and per-candidate error handling so one bad predictor does not stop the whole scan.

### KNN and MICE are not fully multivariate when a target column is provided

Source: `nullsweep/impute/multi/knn/pandas_engine/knn.py:23`, `nullsweep/impute/multi/knn/pandas_engine/knn.py:40`, `nullsweep/impute/multi/knn/pandas_engine/knn.py:54`, `nullsweep/impute/multi/mice/pandas_engine/mice.py:39`, `nullsweep/impute/multi/mice/pandas_engine/mice.py:55`, `nullsweep/impute/multi/mice/pandas_engine/mice.py:73`

Both KNN and MICE choose `target_columns`, fit the sklearn imputer on only those columns, and transform only that same slice. If the user calls `impute_nulls(df, column="age", strategy="knn")`, the imputer sees only `age`.

Reasoning: KNN and MICE are valuable because they can use relationships across features. With a single target column, the current implementation removes the context features and can degenerate into a univariate fill. When `column=None`, it uses columns with missing values but excludes complete predictor columns that may be highly informative.

Improvement idea: separate target columns from feature columns. Fit the imputer on a validated numeric feature matrix that can include complete predictors, then assign only the requested target columns back to the result. Document categorical handling explicitly, either by rejecting non-numeric columns or by adding encoding support.

### Automatic imputation over-selects interpolation

Source: `nullsweep/impute/single/pandas_engine/decision.py:54`, `nullsweep/impute/single/pandas_engine/decision.py:70`, `nullsweep/impute/single/pandas_engine/decision.py:80`

The automatic decider treats a continuous series as ordered/time-series data when its index is monotonic increasing. A normal pandas `RangeIndex` is monotonic, so many ordinary tabular columns qualify for interpolation when their missing ratio is below the sporadic threshold.

Reasoning: interpolation assumes row order carries meaning. In typical tabular data with a default index, row order often has no statistical meaning, so interpolating can produce misleading values compared with a mean/median or model-based strategy.

Improvement idea: only infer time-series behavior from datetime/timedelta indexes or an explicit user option. If "natural ordering" is desired, accept an ordered column or `strategy_params` flag rather than inferring it from any monotonic index. Also remove or use the currently unused `shapiro_p_value` threshold.

### Regression imputation needs stronger target and mutation contracts

Source: `nullsweep/impute/multi/regression/pandas_engine/regression.py:41`, `nullsweep/impute/multi/regression/pandas_engine/regression.py:46`, `nullsweep/impute/multi/regression/pandas_engine/regression.py:56`, `nullsweep/impute/multi/regression/pandas_engine/regression.py:95`, `nullsweep/impute/multi/regression/pandas_engine/regression.py:105`

The pandas regression imputer filters predictors to numeric columns, but it does not validate that the target is numeric before fitting the default `LinearRegression`. Its `transform` writes into the dataframe it receives, unlike KNN and MICE, which copy first.

Reasoning: a categorical target with numeric predictors will fail inside sklearn, and an all-missing target can leave no training rows. The mutation behavior is surprising when compared with nearby multivariate imputers and the public API's copy-by-default stance.

Improvement idea: validate target dtype and training-row count before fitting. Keep linear regression for numeric targets, and either reject categorical targets with a clear error or route them to a classifier/encoder path. Copy in `transform` or document that handler-level transforms mutate while `impute_nulls(..., in_place=False)` is the safe public entry point.

### Dask and Spark regression semantics are not fully aligned with pandas

Source: `nullsweep/impute/multi/regression/dask_engine/regression.py:40`, `nullsweep/impute/multi/regression/dask_engine/regression.py:41`, `nullsweep/impute/multi/regression/dask_engine/regression.py:57`, `nullsweep/impute/multi/regression/spark_engine/regression.py:23`, `nullsweep/impute/multi/regression/spark_engine/regression.py:119`, `nullsweep/impute/multi/regression/spark_engine/regression.py:161`

The Dask implementation uses all non-target columns as predictors without the numeric filtering used by pandas. The Spark implementation filters numeric predictors but ignores the `estimator` argument and still does not restrict targets to numeric columns.

Reasoning: the same public strategy can behave differently across engines and fail at different layers. Users will expect regression imputation to have the same eligibility rules and error messages regardless of dataframe engine.

Improvement idea: centralize regression eligibility rules: numeric target required for linear regression, numeric predictors required unless an encoder is configured, clear behavior for all-missing targets, and explicit notes for engine-specific estimator support.

### Deletion threshold semantics are ambiguous

Source: `nullsweep/deletion/pandas_engine/listwise.py:14`, `nullsweep/deletion/pandas_engine/listwise.py:53`, `nullsweep/deletion/pandas_engine/listwise.py:56`, `Readme.md:82`

The listwise deleter docstring says rows are deleted when they have more than the threshold of missing values, but the implementation keeps rows only when the missing count/proportion is strictly less than the threshold. A row exactly at the threshold is deleted.

The README also says `delete_column` removes columns that meet criteria such as "any or a threshold" of missing values, but `ColumnDeleterPandas` only drops explicit columns or all columns with any missingness.

Reasoning: deletion methods can remove a lot of user data, so threshold boundaries and defaults should be exact. Users need to know whether `threshold=0.5` means delete rows with `> 50%` missing or `>= 50%` missing.

Improvement idea: choose one boundary rule and document it consistently. Consider naming options such as `min_non_missing`, `max_missing`, or `inclusive=True/False`. For column deletion, either implement a column missingness threshold or remove that claim from the README.

### Plot customization kwargs currently break the registry

Source: `nullsweep/api.py:195`, `nullsweep/api.py:219`, `nullsweep/visualization/funcs.py:84`

`plot_missing_values` accepts `**kwargs` and forwards them to `PLOT_FUNCTIONS`, but the registry values are lambdas that accept only `df`.

Reasoning: a user following the docstring and passing a plotting option, such as a color map or figure size, will get a `TypeError`. The design says plots are customizable, but the implementation does not expose that customization path yet.

Improvement idea: store functions directly in `PLOT_FUNCTIONS` and update plot functions to accept relevant kwargs, or remove the kwargs from the public API until customization is supported. Consider adding the correctly spelled `dendrogram` as an alias while keeping `dendogram` for backward compatibility.

### Missing indicators can overwrite existing columns

Source: `nullsweep/flag/pandas_engine/indicator.py:26`, `nullsweep/flag/pandas_engine/indicator.py:37`, `nullsweep/flag/pandas_engine/indicator.py:47`

When `column=None`, the pandas indicator handler creates indicators for every column, including columns with no missing values. It also does not check whether a generated indicator name already exists.

Reasoning: an always-zero indicator for a complete column is sometimes useful, but it is noisy by default. Overwriting an existing `<column>_missing` column can silently destroy user data.

Improvement idea: default to columns with missing values or add a parameter that controls all-column behavior. Validate generated names and raise a clear error or allow a collision policy.

### Optional engine support should distinguish conversion-based support from native support

Source: `nullsweep/impute/multi/knn/factory.py:7`, `nullsweep/impute/multi/knn/factory.py:8`, `nullsweep/impute/multi/mice/factory.py:7`, `nullsweep/impute/multi/mice/factory.py:8`, `nullsweep/impute/multi/regression/factory.py:7`, `nullsweep/impute/multi/regression/factory.py:8`, `nullsweep/utils/decorators.py:50`, `nullsweep/utils/decorators.py:54`, `nullsweep/utils/decorators.py:59`

Some Polars, Dask, and Spark paths route to pandas-oriented handlers and rely on decorators that convert whole dataframes to pandas, then convert results back.

Reasoning: this is a practical compatibility approach, but it is not the same as scalable or native backend execution. For large Dask/Spark datasets, eager conversion can be expensive or impossible.

Improvement idea: document which strategies are native per engine and which are compatibility wrappers. Consider warning when a large Dask/Spark dataframe is about to be collected into pandas.

### Tests do not currently protect the methodological contracts

Source: `tests/test_pattern_df.py:40`, `tests/test_pattern_monotone_service.py:3`, `tests/test_pattern_mtype_mar_based.py:6`

The current test suite still contains stale imports and mocks for older class/module names. Several tests also require optional ML/stats dependencies that are not installed by default.

Reasoning: pytest stops during collection, so behavior such as monotone false positives, auto interpolation decisions, and multivariate imputer feature selection is not currently guarded.

Improvement idea: refresh test imports to current classes, split optional-extra tests behind markers, and add focused tests for the contracts in this review.

## Verification Notes

Focused probes run during this review:

```bash
uv run python -c 'import pandas as pd; from nullsweep.patterns.monotone.pandas_engine import PandasDFPatternDetector; df = pd.DataFrame({"A": [None, None, 1, 1], "B": [None, 1, 1, 1], "C": [1, 1, None, 1]}); print(PandasDFPatternDetector(df).detect_monotone()[0]); print(PandasDFPatternDetector(df).detect_pattern()[0])'
```

Result: `True` and `monotone`, confirming the monotone false-positive case.

```bash
uv run python -c 'import pandas as pd; from nullsweep.impute.single.pandas_engine.decision import SingleImputationStrategyDecider; s = pd.Series([1.0, None, 3.0, 4.0, 5.0, 6.0]); print(type(s.index).__name__, s.index.is_monotonic_increasing); print(SingleImputationStrategyDecider().decide_imputation_strategy(s))'
```

Result: `RangeIndex True` and `interpolate`, confirming the auto-imputation over-selection case.

```bash
uv run python -c 'import pandas as pd; from nullsweep.deletion.pandas_engine.listwise import ListWiseDeleterPandas; df = pd.DataFrame({"a": [None, 1], "b": [2, 3]}); deleter = ListWiseDeleterPandas(threshold=0.5).fit(df); print(deleter.transform(df).to_dict("list"))'
```

Result: only the complete row remains, confirming that exactly 50% missing is deleted for `threshold=0.5`.

```bash
uv run pytest
```

Result: collection failed with five errors from stale imports and missing default optional dependencies (`sklearn`, `statsmodels`).

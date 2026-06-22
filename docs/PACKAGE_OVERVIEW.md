# NullSweep — Package Discovery & Review

> A code + domain walkthrough of the `nullsweep` package (v0.6.0), followed by a
> candid list of likes, dislikes, and concrete improvement suggestions.
>
> Audience: maintainers and contributors. Based on a full read of `nullsweep/`
> source and the `tests/` suite (139 tests, all passing).

---

## 1. What it is, in one sentence

NullSweep is a small, dependency-light Python library for **diagnosing and
handling missing data** in tabular DataFrames. It does three things:

1. **Detect** the *structure* of missingness (global patterns, and a per-feature
   screen for MAR evidence).
2. **Handle** missing values via a single unified entry point — deletion,
   flagging, simple/statistical imputation, and ML-based multivariate
   imputation.
3. **Visualize** missingness with ten ready-made plot types.

It supports **pandas** out of the box and **Polars** through an optional extra,
with everything else (scikit-learn, statsmodels, plotting libs) gated behind
opt-in extras so the base install stays tiny (`pandas` only).

---

## 2. Domain: the problem it solves

### 2.1 Why missing data is its own discipline

Missing values break models and bias statistics. The *right* way to handle them
depends on **why** they are missing. Statistics recognizes three mechanisms
(Rubin's taxonomy):

| Mechanism | Meaning | Example |
|-----------|---------|---------|
| **MCAR** (Missing Completely At Random) | Missingness independent of all data | A sensor randomly drops readings |
| **MAR** (Missing At Random) | Missingness depends on *observed* variables | Income unreported more often by younger people (age is observed) |
| **MNAR** (Missing Not At Random) | Missingness depends on the *unobserved* value itself | High earners hide income |

This matters because the safe imputation strategy differs by mechanism: mean/
median imputation is only unbiased under MCAR; MAR generally needs
model-based/multiple imputation conditioned on the observed predictors; MNAR
cannot be fixed from the data alone.

### 2.2 The shape of missingness (patterns)

Beyond the mechanism, the *pattern* of which cells are missing also matters:

- **Univariate** — only one column has missing values.
- **Monotone** — columns can be ordered so that if column *k* is missing for a
  row, all later columns are missing too (common in longitudinal drop-out). This
  permits efficient sequential imputation.
- **Non-monotone / arbitrary** — no such ordering exists; needs general methods
  like MICE.

NullSweep gives a `detect_global_pattern` that classifies a DataFrame as
`univariate` / `monotone` / `non-monotone`, and a `detect_feature_pattern` that
runs a **logistic-regression screen for MAR evidence** on a chosen column.

### 2.3 Assumptions baked into the library

- Data fits in memory as a single pandas/Polars DataFrame (no Dask/Spark — those
  were removed in the Unreleased changelog entry).
- Column "type" is inferred coarsely into **continuous / categorical / date**
  from dtype only (`Structs.detect_series_type`). An integer-coded category is
  treated as continuous.
- The MAR screen only considers **numeric predictor columns** and tests each one
  **marginally** (one univariate logistic regression per candidate). It reports
  *evidence*, never a definitive mechanism — `undetermined` explicitly does *not*
  claim MCAR.
- KNN/MICE/regression imputers operate on **numeric** columns only; categorical
  targets are rejected with a helpful message.

---

## 3. Public API surface

Everything is re-exported from the top-level package (`from .api import *`):

| Function | Purpose | Returns |
|----------|---------|---------|
| `detect_global_pattern(df)` | Classify whole-DataFrame missingness pattern | `(label, details)` where label ∈ {`univariate`,`monotone`,`non-monotone`} |
| `detect_feature_pattern(df, feature_name, ...)` | MAR screen + MCAR test for one column | `(label, details)` where label ∈ {`MAR_evidence`,`MCAR_consistent`,`undetermined`} |
| `detect_mcar(df, alpha=0.05)` | Little's MCAR test on numeric columns | `(label, details)` where label ∈ {`MCAR_consistent`,`not_MCAR`,`undetermined`} |
| `impute_nulls(df, column=None, strategy="auto", fill_value=None, strategy_params=None, in_place=False, **kwargs)` | Unified missing-value handling | a DataFrame |
| `plot_missing_values(df, plot_type, **kwargs)` | Missingness visualization | a matplotlib `Figure` |

`impute_nulls` is the workhorse. The `strategy` string selects from four
families:

- **Deletion:** `delete_column`, `listwise`
- **Flagging:** `flag` (binary `_missing` indicator columns)
- **Single-column:** `mean`, `median`, `most_frequent`, `least_frequent`,
  `constant`, `interpolate`, `forwardfill`, `backfill`, and `auto`
- **Multivariate / ML:** `knn`, `mice`, `regression`

---

## 4. Architecture & code design

### 4.1 Layered, lazy, factory-driven dispatch

The codebase is organized around a **consistent two-level factory + engine**
pattern, so adding a strategy or a DataFrame backend is mechanical.

```
api.impute_nulls(df, strategy, ...)
  │  validate df → engine name ("pandas" | "polars")   [config.get_dataframe_engine]
  │  deepcopy if not in_place
  ▼
router.ImputeFactory.create_imputer(strategy, engine, ...)
  │  strategy → (module_path, FactoryClass)   [string-keyed registry, lazy import]
  ▼
<Family>Factory.get_handler(engine)
  │  engine → (module_path, HandlerClass, extra)   [lazy import, optional-dep aware]
  ▼
Structs.filter_kwargs_for_class(HandlerClass, params)   [keep only ctor-matching kwargs]
  ▼
handler = HandlerClass(**filtered)
handler.fit_transform(df)
```

Key design choices and where they live:

- **`config.get_dataframe_engine`** ([config.py](../nullsweep/config.py)) detects
  the backend *without importing Polars* — it checks
  `type(df).__module__.split(".")[0] == "polars"`. Clever: importing NullSweep
  never imports Polars.
- **Lazy optional imports** ([utils/optional.py](../nullsweep/utils/optional.py)):
  every factory stores `(module_path, class_name, extra)` as *strings* and only
  `import_module`s on demand. If the extra is missing, the user gets a targeted
  message like `pip install 'nullsweep[ml]'`. Extras map: `polars`, `ml`
  (scikit-learn), `stats` (statsmodels/scipy), `viz` (matplotlib/seaborn/etc.).
- **`Structs.filter_kwargs_for_class`** ([utils/structs.py](../nullsweep/utils/structs.py))
  introspects a constructor signature with `inspect` and silently drops kwargs
  the handler doesn't accept. This lets one generic `params` dict flow to many
  differently-shaped handlers.
- **`AHandler`** ([bases/handler.py](../nullsweep/bases/handler.py)) is the
  scikit-learn-style ABC: `fit`, `transform`, and a concrete
  `fit_transform`. Every imputer/deleter/flagger implements it, so they are
  composable and predictable.
- **Polars interop via decorators** ([utils/decorators.py](../nullsweep/utils/decorators.py)):
  `@to_pandas` / `@series_to_pandas` convert Polars → pandas on the way in and
  back on the way out. This is how ML imputers and all visualizations support
  Polars *without a native Polars implementation* — they round-trip through
  pandas. (Single-column imputation, by contrast, has true native Polars
  engines.)

### 4.2 Module map

```
nullsweep/
├── api.py            # public functions (the only thing users import)
├── config.py         # engine detection (pandas/polars), DataType alias
├── router.py         # ImputeFactory: strategy → family factory
├── bases/handler.py  # AHandler ABC (fit/transform/fit_transform)
├── utils/
│   ├── optional.py   # lazy optional-dependency imports + install messages
│   ├── decorators.py # @to_pandas / @series_to_pandas Polars bridges
│   ├── structs.py    # series type detection, kwarg filtering
│   └── dummies.py    # synthetic DataFrame generators (test/demo helpers)
├── patterns/
│   ├── df.py             # DatasetPatternManager (global: "coarse" approach)
│   ├── feature.py        # FeaturePatternManager (per-feature)
│   ├── monotone/         # univariate/monotone/non-monotone detectors (pd + pl)
│   ├── mtype/mar_based.py# MAR detection dispatcher
│   ├── mar/              # logistic-regression MAR screen (numeric + one-hot
│   │                     #   categorical, marginal or multivariable); pl reuses pd
│   └── mcar/little.py    # Little's (1988) MCAR test (EM-based)
├── impute/
│   ├── single/          # mean/median/mode/constant/interp/ffill/bfill + "auto"
│   │   ├── manager.py    # shim → pandas_engine.manager
│   │   ├── factory.py    # engine selection
│   │   ├── pandas_engine/ # decision.py (auto chooser) + concrete imputers
│   │   └── polars_engine/ # native Polars equivalents
│   └── multi/
│       ├── knn/         # sklearn KNNImputer wrapper
│       ├── mice/        # sklearn IterativeImputer wrapper
│       └── regression/  # per-column regression imputer
├── deletion/            # column-wise + listwise (row) deletion (pd + pl)
├── flag/                # binary missing-indicator columns (pd + pl)
├── visualization/funcs.py # 10 plot types, registry-dispatched
└── implementations/polars_simple_imputer.py  # standalone PolarsImputer (legacy?)
```

### 4.3 The `auto` strategy (the interesting bit of logic)

[`SingleImputationStrategyDecider`](../nullsweep/impute/single/pandas_engine/decision.py)
picks a per-column strategy:

- **categorical** → `most_frequent`
- **date** → `interpolate`
- **continuous**:
  - if the column behaves like a time series (datetime/timedelta index, *or*
    `allow_ordered_interpolation=True` with a monotonic index) **and** missing
    values are *sporadic* (missing ratio < 0.2) → `interpolate`
  - else, skew-based: `|skew| < 0.5` → `mean`, otherwise `median`

This is a sensible, defensible heuristic: symmetric data → mean, skewed →
median, time-ordered sparse gaps → interpolation.

### 4.4 Pattern detection internals

- **Global** ([monotone/pandas_engine.py](../nullsweep/patterns/monotone/pandas_engine.py)):
  `detect_univariate` returns the single missing column if exactly one column has
  NaNs. `detect_monotone` computes the N×N boolean implication matrix over
  missing-bearing columns (`col2 is missing whenever col1 is missing`) with one
  vectorized matrix product, orders columns by missing count, and declares
  *monotone* if every consecutive pair in that order satisfies the implication.
- **Feature MAR screen** ([mar/base.py](../nullsweep/patterns/mar/base.py),
  [mar/pandas_lr.py](../nullsweep/patterns/mar/pandas_lr.py)): for the target
  column, build a binary "is-missing" indicator and regress it (logistic) on the
  candidate predictors. Numeric predictors enter directly; categorical predictors
  are one-hot encoded (drop-first) and judged as a group (any term significant).
  By default each candidate is screened **marginally** (one model per candidate);
  `multivariate=True` fits a single joint model to catch confounding. A candidate
  counts as MAR evidence only if **all three** gates pass:
  1. predictor (or any group term) p-value < threshold (Bonferroni-corrected by
     number of candidates in marginal mode),
  2. McFadden pseudo-R² > threshold (default 0.2 — strong; tunable),
  3. likelihood-ratio test p-value < threshold.
  The Polars detector ([mar/polars_lr.py](../nullsweep/patterns/mar/polars_lr.py))
  is a thin subclass that converts to pandas and reuses this logic.
- **Feature MCAR test** ([mcar/little.py](../nullsweep/patterns/mcar/little.py)):
  when the MAR screen finds nothing, `detect_feature_pattern` runs **Little's
  (1988) MCAR test** — EM estimation of a multivariate-normal mean/covariance on
  the numeric columns, then a chi-squared comparison of pattern-wise observed
  means. Failing to reject → `MCAR_consistent`; rejecting (or unable to run) →
  `undetermined`. Also exposed standalone as `detect_mcar`.

---

## 5. Quality signals

- **Tests:** 139 tests across 16 files, all green. Coverage spans the decision
  logic, each imputer family, deletion thresholds, flag collisions, both pattern
  detectors, the MAR logistic math, and engine-support routing. Good breadth.
- **Honest labeling:** the API deliberately returns `MAR_evidence` /
  `undetermined` rather than over-claiming MCAR — and the docstrings say so.
- **Backward-compat care:** deprecated `feature`/`feature_name` kwargs, a
  `dendogram` misspelling alias, and shim modules (`impute/single/manager.py`)
  are all retained intentionally.
- **Defensive validation:** thresholds, fill values, column existence, indicator
  name collisions, non-numeric targets, and "≥2 numeric columns" preconditions
  are all checked with clear error messages.

---

## 6. Likes 👍

1. **Tiny core, opt-in everything else.** Base install is just pandas; ML, stats,
   viz, and Polars are extras. The lazy-import machinery makes this seamless and
   gives genuinely helpful "install this extra" errors.
2. **One coherent extensibility pattern.** Strategy registry → family factory →
   engine handler → `AHandler`. Once you've read one path, you've read them all.
   Adding a backend or strategy is low-risk and mechanical.
3. **Polars without importing Polars.** Engine detection by module name and the
   `@to_pandas` bridge are elegant ways to support a second backend with minimal
   duplicated code.
4. **The `auto` heuristic is thoughtful** (skew → mean/median, time-ordered +
   sparse → interpolate) and configurable via `strategy_params`.
5. **Statistically literate.** A Bonferroni-corrected, multi-gated logistic MAR
   screen and a real monotone-pattern detector are well above the usual
   "df.fillna(df.mean())" tutorial fare. The refusal to overclaim mechanisms is
   commendable.
6. **Unified, well-documented entry point.** `impute_nulls` collapses ~15
   strategies behind one signature; the README and docstrings are thorough.
7. **Solid test suite** that exercises real edge cases (empty columns, collisions,
   all-null columns, threshold equality semantics).

---

## 7. Dislikes 👎

1. ~~**`in_place` is misleading.** Several handlers (`knn`, `mice`, `regression`,
   `flag`, `listwise`) internally `df.copy()` or return a filtered slice, so
   `in_place=True` does **not** mutate the caller's DataFrame for those
   strategies — while single-column imputers *do* mutate.~~ **FIXED:**
   `impute_nulls` now reconciles the original pandas object to the handler's
   result (`_apply_result_in_place`), so `in_place=True` is honored uniformly for
   fills, added columns, dropped columns, and dropped rows. Polars is immutable,
   so `in_place=True` warns and returns a new frame.
2. ~~**Silent kwarg dropping.** `Structs.filter_kwargs_for_class` discards any
   kwarg a handler doesn't declare. A typo like `n_neighbours=10` is silently
   ignored.~~ **FIXED:** the router now validates-then-warns — any user-supplied
   keyword (including a set `fill_value`/`strategy_params`) the handler doesn't
   accept raises a `UserWarning` naming the dropped key and listing the accepted
   parameters (`ImputeFactory._warn_dropped_kwargs`). Handlers with `**kwargs`
   are detected and exempted.
3. ~~**Deprecation via `print`, not `warnings.warn`.**~~ **FIXED:** the deprecated
   `feature`/`feature_name` path now emits a real `DeprecationWarning` and pops
   the alias from `kwargs` so it no longer leaks into handlers.
4. ~~**Coarse type inference.** Type is dtype-only: integer-coded categoricals are
   "continuous" (so `auto` will mean/median-impute a category code)~~ **PARTLY
   FIXED:** the `auto` decider now applies a content/cardinality heuristic
   (`SingleImputationStrategyDecider._is_discrete_categorical`) — integer/boolean
   codes with few, repeating distinct values fall back to `most_frequent` instead
   of mean/median. Tunable, with an escape hatch
   (`strategy_params={"detect_numeric_categorical": False}`). Note: the dtype-only
   `Structs.detect_series_type` is intentionally left unchanged because it also
   drives imputer *dispatch* for explicit strategies (reclassifying would break
   `mean`/`median`/`interpolate` on integer columns). Object/string is still
   always "categorical" — refining that (numeric-as-string, high-cardinality free
   text) remains open.
5. ~~**MAR screen blind spots.** It only tests *numeric* predictors and only
   *marginally*... `pseudo_r_squared_threshold=0.2` is a strong, undocumented
   gate.~~ **FIXED:** the screen now (a) includes categorical predictors via
   one-hot encoding (`include_categorical`, default on), (b) offers a
   `multivariate` joint-model mode to catch confounded MAR, and (c) exposes and
   documents `p_value_threshold`/`pseudo_r_squared_threshold` through
   `detect_feature_pattern`. The pseudo-R² gate default (0.2) is kept for
   backward compatibility but documented as deliberately strong, with guidance to
   lower it for more sensitivity. Additionally, `detect_feature_pattern` now
   reports a three-way label (`MAR_evidence` / `MCAR_consistent` /
   `undetermined`) backed by **Little's MCAR test** (also exposed as
   `detect_mcar`). *Caveat that remains:* deterministic missingness (missing iff
   a condition) causes logistic perfect separation and can still go undetected —
   inherent to logistic screening, not specific to this library.
6. ~~**Quadratic monotone detection.** `detect_monotone` ... is
   Python-loop-bound.~~ **FIXED:** the implication matrix is now computed with a
   single vectorized boolean matrix product (`conflict = mask.T @ ~mask`) in a
   shared base helper (`ADataFramePatternDetector._monotone_implications`), and
   the decision still uses only the missing-count-ordered consecutive chain. The
   Polars engine — which previously ran N² separate Polars queries — reuses the
   same numpy path (~134 ms for a 200×200 / 2000-row frame). The full matrix is
   retained because it is part of the returned/ tested contract.
7. ~~**`build/` tree in the working directory.**~~ **FIXED:** the stale
   `build/`, `dist/`, and `nullsweep.egg-info/` artifacts were removed from disk.
   They were never actually git-*tracked* (already covered by `.gitignore`), but
   were cluttering the working tree as an outdated snapshot of the source; the
   editable install resolves modules from source and metadata falls back to the
   site-packages dist-info, so removal is safe. (Correction to an earlier draft:
   `PolarsImputer` in
   [implementations/polars_simple_imputer.py](../nullsweep/implementations/polars_simple_imputer.py)
   is **not** dead — `SimpleImputerWrapperPolars` wraps it, so it *is* on the
   Polars routing path.)
8. ~~**`DataType = Any`.**~~ **FIXED:** `DataType` is now
   `Union[pd.DataFrame, "pl.DataFrame"]` (a `TypeAlias`, with Polars imported only
   under `TYPE_CHECKING` and referenced lazily via a forward string), so importing
   NullSweep still never requires Polars while users and IDEs see the real
   "pandas-or-polars" contract on the public API. Trade-off: leaf files doing
   concrete pandas ops on a `DataType` value now surface the same (pre-existing)
   pandas-stubs false positives already present across the typed codebase; no
   genuine new type errors were introduced.
9. ~~**Mutation-in-fit smell.**~~ **FIXED:** `fit` no longer overwrites the user's
   `column`/`columns` argument. Resolved columns now live in a separate
   `target_columns` attribute (`RegressionImputer`, the single-imputation
   managers, and the missing-indicators), and the column deleters normalize a
   `str` argument into a local instead of mutating `self.columns`. Re-fitting the
   same instance on a different frame now re-resolves correctly. (KNN/MICE already
   used `target_columns`; `ListWiseDeleter` and the leaf imputers never mutated.)
10. ~~**Pinned exact dependency versions** in a *library*.~~ **FIXED:** the core
    dependency and the `polars`/`ml`/`stats`/`viz`/`all` extras now use
    compatible-range specifiers (e.g. `pandas>=2.0,<3`, `scikit-learn>=1.3`),
    avoiding resolver conflicts downstream. Exact pins are retained only in the
    `test`/`dev` extras for reproducible development.

---

## 8. Suggested improvements 🔧

**Correctness / API**
- ~~Make `in_place` semantics uniform~~ **(done)** — honored everywhere by writing
  back into the passed pandas object; Polars warns and returns a new frame.
- ~~Replace silent kwarg filtering with **validate-then-warn**~~ **(done)** — the
  router warns with the dropped key(s) and the accepted parameter list.
- ~~Switch deprecation `print`s to `warnings.warn(..., DeprecationWarning)`~~ **(done)**.

**Domain depth**
- ~~Add an explicit **MCAR test** (Little's)~~ **(done)** — `detect_mcar` plus a
  three-way `detect_feature_pattern` label (MAR / MCAR-consistent / undetermined).
- ~~Extend the MAR screen to **categorical predictors** and a **multivariable**
  model option~~ **(done)** — `include_categorical` (default on) and `multivariate`.
- ~~Make the pseudo-R² and p-value gates first-class, documented parameters~~
  **(done)** — forwarded through and documented on `detect_feature_pattern`.
- ~~Improve type inference: add a cardinality/content heuristic~~ **(done for
  numeric→categorical in the `auto` decider)** — still open: an `object`-content
  heuristic (numeric-as-string, high-cardinality text) and a user-supplied
  per-column type override (a `dtypes`/`column_types` map).

**Performance**
- ~~Vectorize monotone detection~~ **(done)** — single numpy boolean matrix
  product replaces the O(N²) Python loop, shared by the pandas and Polars engines.

**Hygiene**
- ~~Remove `build/` from the repo~~ **(done)** — removed `build/`, `dist/`, and
  `nullsweep.egg-info/`; `.gitignore` already covered them.
- ~~Loosen dependency pins to compatible ranges~~ **(done)** — ranges on the core
  dep and feature extras; exact pins kept only in `dev`/`test`.
- ~~Give `DataType` real meaning~~ **(done)** — now
  `Union[pd.DataFrame, "pl.DataFrame"]` with a `TYPE_CHECKING` Polars import.
- ~~Add a short **mechanism→strategy decision guide** to the README~~ **(done)** —
  "Choosing a Strategy" section maps MCAR/MAR/MNAR, pattern type, and data type to
  the recommended `impute_nulls` strategy.

**Testing**
- ~~Add tests asserting `in_place` behavior per strategy~~ **(done)** — see
  `tests/test_api_in_place.py`.
- ~~Add a property/round-trip test for the Polars `@to_pandas` bridge on the ML
  imputers~~ **(done)** — see `tests/test_polars_ml_bridge.py`.

---

## 9. TL;DR

NullSweep is a well-structured, statistically-aware missing-data toolkit with a
clean factory architecture, genuinely lightweight install footprint, and a
strong test suite. Its standout qualities are the lazy optional-dependency
design and the honest, multi-gated pattern detection — now surfaced for users via
a README mechanism→strategy guide. Nearly all of the original dislikes have been
addressed: `in_place` consistency, silently-dropped kwargs, `print`-based
deprecation, integer-coded categoricals in `auto`, the MAR-screen blind spots
(categorical predictors, confounding, the pseudo-R² gate) plus a new Little's MCAR
test, vectorized monotone detection, fit-time argument mutation, hard dependency
pins, `build/` in VCS, and the `DataType = Any` alias. The main remaining
refinement is the still-coarse handling of `object`/string columns (numeric-as-
string / high-cardinality text) and an optional per-column type override.

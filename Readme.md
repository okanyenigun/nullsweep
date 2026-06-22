# NullSweep

NullSweep is a Python library designed for detecting and handling patterns of missing data in pandas DataFrames. This tool provides a simple API to identify global missing data patterns across the entire dataset, patterns related to specific features within the dataset, and to impute missing values using various strategies.

It supports **pandas** DataFrames by default and **Polars** DataFrames through the optional Polars extra.

## Features

- Detect global patterns of missing data in a DataFrame.
- Detect missing data patterns in specific features/columns of a DataFrame.
- Impute missing data in specific features or across the entire DataFrame using a variety of strategies.
- Utilizes a modular approach with different pattern detection and imputation strategies.
- Visualize missing data patterns for better understanding and analysis.

## Installation

Install NullSweep using pip:

```bash
pip install nullsweep
```

The default install includes pandas support only. Optional Polars and feature groups can be installed with extras:

```bash
pip install "nullsweep[polars]"
pip install "nullsweep[ml]"     # KNN, MICE, and regression imputers
pip install "nullsweep[stats]"  # MAR logistic pattern detection
pip install "nullsweep[viz]"    # missing-value visualizations
pip install "nullsweep[all]"
```

## Usage

### Detect Global Patterns

To detect global missing data patterns in a pandas DataFrame:

```python
import pandas as pd
from nullsweep import detect_global_pattern

# Sample DataFrame
data = {'A': [1, 2, None], 'B': [None, 2, 3]}
df = pd.DataFrame(data)

# Detect global missing data pattern
pattern, details = detect_global_pattern(df)
print("Detected Pattern:", pattern)
print("Details:", details)
```

### Detect Feature-Specific Patterns

To detect missing data patterns in a specific feature of a pandas DataFrame:

```python
import pandas as pd
from nullsweep import detect_feature_pattern

# Sample DataFrame
data = {'A': [1, None, 3], 'B': [4, 5, 6]}
df = pd.DataFrame(data)

# Detect feature-specific missing data pattern
feature_name = 'A'
pattern, details = detect_feature_pattern(df, feature_name)
print("Detected Pattern:", pattern)
print("Details:", details)
```

Feature-level detection returns one of three labels:

- **`MAR_evidence`** — the logistic screen found an association between the feature's missingness and one or more observed predictors. Both numeric and (by default) categorical predictors are screened; categorical columns are one-hot encoded.
- **`MCAR_consistent`** — no MAR evidence was found and Little's MCAR test (run on the dataset's numeric columns) failed to reject MCAR. This does not *prove* MCAR.
- **`undetermined`** — no MAR evidence, and MCAR was either rejected or could not be tested (possible MNAR, confounding, or insufficient data).

`details` contains `mar_predictors` (a per-predictor evidence map) and, when run, `mcar_test` (Little's test statistic, degrees of freedom, and p-value).

Useful options:

```python
# Catch confounded MAR with a single joint model instead of marginal screens
pattern, details = detect_feature_pattern(df, "A", multivariate=True)

# The pseudo R-squared gate (default 0.2) is deliberately strong and can hide
# weak-but-real MAR signals. Lower it to increase sensitivity:
pattern, details = detect_feature_pattern(df, "A", pseudo_r_squared_threshold=0.05)

# Screen numeric predictors only / skip the MCAR step:
pattern, details = detect_feature_pattern(df, "A", include_categorical=False, run_mcar_test=False)
```

### Test for MCAR (Little's test)

Run Little's (1988) MCAR test directly on the numeric columns of a DataFrame:

```python
from nullsweep import detect_mcar

label, details = detect_mcar(df)          # label: MCAR_consistent | not_MCAR | undetermined
print(label, details["p_value"], details["statistic"], details["df"])
```

Failing to reject MCAR (`MCAR_consistent`) does not prove the data are MCAR; it only means no MCAR-violating signal was found in the observed-variable means. The MCAR/MAR utilities require the `stats` extra (`pip install "nullsweep[stats]"`).

### Choosing a Strategy (Mechanism → Strategy Guide)

The detection tools above exist so you can pick an imputation strategy that matches **why** values are missing. Imputing without regard to the mechanism is the most common way to silently bias a dataset.

**Recommended workflow**

```python
import nullsweep as ns

shape, _ = ns.detect_global_pattern(df)            # "univariate" | "monotone" | "non-monotone"
mechanism, _ = ns.detect_feature_pattern(df, "income")  # "MAR_evidence" | "MCAR_consistent" | "undetermined"
mcar_label, _ = ns.detect_mcar(df)                 # dataset-level MCAR check

df = ns.impute_nulls(df, column="income", strategy="mice")  # strategy chosen from the tables below
```

**Mechanism → recommended approach**

| Mechanism (`detect_feature_pattern` / `detect_mcar`) | Why | Recommended `strategy` |
|---|---|---|
| **MCAR** (`MCAR_consistent`) | Simple estimates stay unbiased | `mean`/`median` (continuous), `most_frequent` (categorical), `auto`; or `listwise` if only a few rows are affected |
| **MAR** (`MAR_evidence`) | Must condition on the observed predictors | `mice` (arbitrary patterns), `knn`, or `regression`; avoid plain `mean`/`median` (biased). Add a `flag` column to keep the missingness signal |
| **MNAR / `undetermined`** | No purely data-driven fix | `flag` (indicator) + domain knowledge, or a `constant` sentinel; treat missingness as a feature. Imputed values here are assumptions — document them |

> `undetermined` means no MAR evidence was found *and* MCAR was rejected or untestable — it may be MNAR or simply under-powered data, so proceed carefully.

**Pattern type → strategy**

| Global pattern (`detect_global_pattern`) | Recommended `strategy` |
|---|---|
| **univariate** (one column) | A single-column method: `mean`/`median`/`most_frequent`/`interpolate` |
| **monotone** (nested drop-out) | `regression` / `mice`; `forwardfill`/`backfill` for time-ordered data |
| **non-monotone** (arbitrary) | `mice` (designed for arbitrary patterns) or `knn` |

**Data type → strategy** (what `auto` applies per column)

| Column type | Strategy |
|---|---|
| Continuous | `mean` (symmetric) / `median` (skewed); `interpolate` when time-ordered |
| Categorical (including integer codes) | `most_frequent` / `least_frequent` / `constant` |
| Datetime / ordered | `interpolate` / `forwardfill` / `backfill` |
| Column mostly missing | `delete_column` (via `threshold`) |

When in doubt, `strategy="auto"` applies the data-type rules above on a per-column basis.

### Impute Missing Values

To handle missing values in a pandas DataFrame, the `impute_nulls` function offers a unified interface for various imputation strategies. Below is a comprehensive list of supported strategies, grouped by their functionality, and details about the parameters this function accepts.

#### **Imputation Strategies**

- **Deletion-Based Strategies**:

  - **`delete_column`**: Removes explicit columns, columns with any missing values by default, or columns whose missing count/proportion is greater than or equal to `threshold`.
  - **`listwise`**: Deletes rows whose missing count/proportion is greater than or equal to `threshold`.

- **Flagging Strategy**:

  - **`flag`**: Creates binary indicator columns for missing values. By default, `column=None` flags only columns that contain missing values; pass `include_all_columns=True` to flag every column.

- **Nearest Neighbors Strategies**:

  - **`knn`**: Uses K-Nearest Neighbors imputation on numeric columns. When a target column is specified, complete numeric predictor columns are still used as context, but only the requested target column is written back.

- **Multivariate Strategies**:

  - **`mice`**: Performs multiple imputation using chained equations (MICE) on numeric columns. When a target column is specified, complete numeric predictor columns are still used as context, but only the requested target column is written back.
  - **`regression`**: Uses regression-based imputation for numeric target columns, where missing values are predicted using regression models fitted on non-missing data and numeric predictors.

KNN and MICE reject non-numeric target columns. Encode categorical features first, or use a categorical imputation strategy such as `most_frequent`, `least_frequent`, or `constant`.

- **Continuous Features**:

  - **`mean`**: Replaces missing values with the mean of the column.
  - **`median`**: Replaces missing values with the median of the column.
  - **`most_frequent`**: Replaces missing values with the most frequent value in the column.
  - **`constant`**: Replaces missing values with a user-provided constant value.
  - **`interpolate`**: Uses interpolation (linear or polynomial) to estimate missing values.
  - **`forwardfill`**: Fills missing values with the last non-missing value in a forward direction.
  - **`backfill`**: Fills missing values with the next non-missing value in a backward direction.

- **Categorical Features**:

  - **`most_frequent`**: Replaces missing values with the most frequent value.
  - **`least_frequent`**: Replaces missing values with the least frequent value.
  - **`constant`**: Replaces missing values with a user-provided constant value.
  - **`forwardfill`**: Fills missing values with the last non-missing value in a forward direction.
  - **`backfill`**: Fills missing values with the next non-missing value in a backward direction.

- **Date Features**:

  - **`interpolate`**: Uses time-based interpolation to estimate missing values.
  - **`forwardfill`**: Fills missing values with the last non-missing value in a forward direction.
  - **`backfill`**: Fills missing values with the next non-missing value in a backward direction.

- **Automatic Strategy Detection**:
  - **`auto`**: Automatically determines the best strategy for each column based on its data type and characteristics. Continuous columns use interpolation only when they have a datetime/timedelta index, unless ordered interpolation is explicitly enabled. Numeric columns that look like integer/boolean category codes (few, repeating distinct whole-number values) are imputed with `most_frequent` instead of mean/median; disable this with `strategy_params={"detect_numeric_categorical": False}`.

---

#### **Parameters**

- **`df`** _(pd.DataFrame)_:  
  The input pandas DataFrame containing the data to process. Must not be empty.

- **`column`** _(Optional[Union[Iterable, str]])_:  
  The target column(s) for imputation. Can be a single column name (str), a list of column names (Iterable), or `None`. If `None`, all columns with missing values will be considered for imputation.

- **`strategy`** _(str)_:  
  The imputation strategy to use. Refer to the above list for supported strategies. Defaults to `"auto"`.

- **`fill_value`** _(Optional[Any])_:  
  A constant value to use for imputation when the strategy is `"constant"`.

- **`strategy_params`** _(Optional[Dict[str, Any]])_:  
  Additional parameters to configure the imputation strategy. Examples include:

  - For `interpolate`: `{"method": "linear", "order": 2}` to specify a polynomial interpolation.
  - For `auto`: `{"allow_ordered_interpolation": True}` to allow continuous columns with a monotonic non-temporal index to use interpolation when missing values are sparse, or `{"detect_numeric_categorical": False}` to disable treating integer/boolean-coded numeric columns as categorical.
  - For `delete_column` and `listwise`: pass `threshold` directly, such as `threshold=0.5`. Float thresholds are missing-value proportions, integer thresholds are missing-value counts, and equality is deleted.
  - For `flag`: pass `include_all_columns=True` directly to create always-zero indicators for complete columns too.
  - For `constant`: `{"fill_value": 0}` for numeric columns or `"missing"` for categorical columns.

- **`in_place`** _(bool)_:  
  Whether to modify the input DataFrame in place. If `True`, the DataFrame is updated directly. If `False`, a copy of the DataFrame is returned. Defaults to `False`.

- **`**kwargs`\*\* _(Any)_:  
  Additional arguments for handler-specific configurations or compatibility.

```python
import pandas as pd
import nullsweep as ns

# Sample DataFrame
data = {
    'Age': [25, 30, None, 35, 40],
    'Gender': ['Male', 'Female', None, 'Female', 'Male']
}
df = pd.DataFrame(data)

# Impute missing values in 'Age' using mean
df = ns.impute_nulls(df, column='Age', strategy='mean')

# Impute missing values in 'Gender' using the most frequent value
df = ns.impute_nulls(df, column='Gender', strategy='most_frequent')

# Impute missing values in 'Age' using linear interpolation
df = ns.impute_nulls(df, column='Age', strategy='interpolate')

# Impute missing values for multiple columns
df = ns.impute_nulls(df, column=['Age', 'Gender'], strategy='interpolate')

# Impute all features with missing values using automatic strategy detection
df = ns.impute_nulls(df)

# Drop rows with missing values
df = ns.impute_nulls(df, strategy="listwise")

# Create missing flags for multiple columns in new columns
df = ns.impute_nulls(df, column=['Age', 'Gender'], strategy="flag")

```

### Visualize Missing Values

Options: 'heatmap', 'correlation', 'percentage', 'matrix', 'dendrogram', 'dendogram', 'upset_plot', 'pair', 'wordcloud', 'histogram'

```python

figure = ns.plot_missing_values(df, "heatmap", figsize=(8, 4), cmap="magma")
```

## Contributing

Contributions are welcome! Please feel free to submit pull requests, open issues, or suggest improvements.

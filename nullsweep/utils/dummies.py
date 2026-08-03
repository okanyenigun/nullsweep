import pandas as pd
import numpy as np
from typing import Literal


def _to_engine(df: pd.DataFrame, engine: str) -> object:
    if engine == "polars":
        import polars as pl
        return pl.from_pandas(df)
    return df


def make_univariate_missing_df(
    engine: Literal["pandas", "polars"] = "pandas",
) -> object:
    """
    DataFrame where **only one column** (``C``) has missing values.

    detect_global_pattern → ``"univariate"``
    """
    df = pd.DataFrame(
        {
            "A": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
            "B": [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0],
            "C": [1.0, np.nan, 3.0, np.nan, 5.0, np.nan, 7.0, 8.0, 9.0, 10.0],
            "D": [5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0],
        }
    )
    return _to_engine(df, engine)


def make_monotone_missing_df(
    engine: Literal["pandas", "polars"] = "pandas",
) -> object:
    """
    DataFrame with a strict monotone chain: missing(A) ⊆ missing(B) ⊆ missing(C).

    Row 0 → A, B, C all missing.
    Row 1 → only B, C missing.
    Row 2 → only C missing.
    Rows 3-9 → no missing values.

    detect_global_pattern → ``"monotone"``
    """
    df = pd.DataFrame(
        {
            "A": [np.nan, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0],
            "B": [np.nan, np.nan, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0],
            "C": [np.nan, np.nan, np.nan, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0],
            "D": [10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0],
        }
    )
    return _to_engine(df, engine)


def make_non_monotone_missing_df(
    engine: Literal["pandas", "polars"] = "pandas",
) -> object:
    """
    DataFrame where multiple columns have missing values that **cross** each
    other — no column's missing set is a subset of another's.

    Row 0 → A missing, B observed.
    Row 1 → A observed, B missing.
    Row 2 → C missing, A and B observed.

    detect_global_pattern → ``"non-monotone"``
    """
    df = pd.DataFrame(
        {
            "A": [np.nan, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
            "B": [1.0, np.nan, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
            "C": [1.0, 2.0, np.nan, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
            "D": [10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0],
        }
    )
    return _to_engine(df, engine)


def make_mar_evidence_df(
    engine: Literal["pandas", "polars"] = "pandas",
    n: int = 500,
    seed: int = 0,
) -> object:
    """
    The missingness of ``target`` is strongly driven by the observed column
    ``driver``: rows with a large ``driver`` are far more likely to have
    ``target`` missing. The MAR screen regresses the missingness indicator on
    the other columns and finds a significant, well-fitting predictor.

    Intended feature: ``"target"``.
    detect_feature_pattern(df, "target") → ``"MAR_evidence"``
    """
    rng = np.random.RandomState(seed)

    driver = rng.normal(0.0, 1.0, size=n)
    context = rng.normal(5.0, 2.0, size=n)  # unrelated numeric column
    target = rng.normal(100.0, 15.0, size=n)

    # Missingness probability rises steeply with the (standardized) driver, so
    # the relationship is strong but not perfectly separable.
    z = 2.5 * (driver - driver.mean()) / driver.std()
    prob_missing = 1.0 / (1.0 + np.exp(-z))
    missing = rng.random(size=n) < prob_missing

    target = target.copy()
    target[missing] = np.nan

    df = pd.DataFrame({"driver": driver, "context": context, "target": target})
    return _to_engine(df, engine)


def make_mcar_consistent_df(
    engine: Literal["pandas", "polars"] = "pandas",
    n: int = 500,
    seed: int = 0,
) -> object:
    """
    The missingness of ``target`` is completely random and unrelated to any
    other column. The MAR screen finds no predictor, and Little's MCAR test —
    run over the two fully observed numeric columns plus ``target`` — fails to
    reject the MCAR null.

    Intended feature: ``"target"``.
    detect_feature_pattern(df, "target") → ``"MCAR_consistent"``
    """
    rng = np.random.RandomState(seed)

    feature_a = rng.normal(0.0, 1.0, size=n)
    feature_b = rng.normal(10.0, 3.0, size=n)
    target = rng.normal(50.0, 8.0, size=n)

    # Missingness independent of every column (coin flip).
    missing = rng.random(size=n) < 0.3
    target = target.copy()
    target[missing] = np.nan

    df = pd.DataFrame({"feature_a": feature_a, "feature_b": feature_b, "target": target})
    return _to_engine(df, engine)


def make_undetermined_df(
    engine: Literal["pandas", "polars"] = "pandas",
    n: int = 300,
    seed: int = 0,
) -> object:
    """
    The missingness of ``target`` is unrelated to the observed columns (so the
    MAR screen finds nothing), but there is only a single numeric column, so
    Little's MCAR test cannot run (it needs at least two numeric columns with
    variance). With no MAR evidence and no usable MCAR test, the mechanism
    cannot be classified.

    Intended feature: ``"target"``.
    detect_feature_pattern(df, "target") → ``"undetermined"``
    """
    rng = np.random.RandomState(seed)

    target = rng.normal(0.0, 1.0, size=n)
    group = rng.choice(["A", "B", "C"], size=n)      # categorical, unrelated
    region = rng.choice(["north", "south"], size=n)  # categorical, unrelated

    # Missingness independent of the categorical columns.
    missing = rng.random(size=n) < 0.3
    target = target.copy()
    target[missing] = np.nan

    df = pd.DataFrame({"target": target, "group": group, "region": region})
    return _to_engine(df, engine)


def make_impute_demo_df(
    engine: Literal["pandas", "polars"] = "pandas",
) -> object:
    """
    A small mixed-type DataFrame with missing values in every column, built for
    demonstrating ``impute_nulls`` across strategies:

    - three numeric columns (``age``, ``income``, ``score``) — usable by the
      statistical (``mean``/``median``), directional (``interpolate``/
      ``backfill``/``forwardfill``) and multivariate (``knn``/``mice``/
      ``regression``) strategies;
    - two categorical columns (``category``, ``city``) — usable by
      ``most_frequent``/``least_frequent``/``constant`` and the directional fills.

    Ten rows, fully deterministic (no randomness) so results are reproducible.
    """
    df = pd.DataFrame(
        {
            "age": [25.0, np.nan, 32.0, 40.0, np.nan, 28.0, 55.0, 33.0, np.nan, 47.0],
            "income": [50000.0, 62000.0, np.nan, 81000.0, 59000.0, np.nan, 95000.0, 70000.0, 66000.0, np.nan],
            "score": [0.80, 0.62, 0.91, np.nan, 0.70, 0.55, np.nan, 0.85, 0.66, 0.74],
            "category": ["A", "B", np.nan, "A", "C", "B", np.nan, "A", "B", "C"],
            "city": ["NY", np.nan, "LA", "SF", "NY", np.nan, "LA", "SF", "NY", "LA"],
        }
    )
    return _to_engine(df, engine)


def make_viz_demo_df(
    engine: Literal["pandas", "polars"] = "pandas",
    n: int = 60,
    seed: int = 7,
) -> object:
    """
    A 60-row mixed-type DataFrame with **structured** missingness, built for
    demonstrating ``plot_missing_values``. The missingness is deliberately not
    uniform so the visualizations reveal real structure:

    - ``income`` goes missing whenever ``age`` is missing (plus a little on its
      own), so their gaps are strongly correlated — visible as a bright cell in
      the correlation plot and a tight cluster in the dendrogram;
    - ``age`` (~20%), ``score`` (~15%), ``category`` (~10%) and ``city`` (~5%)
      carry progressively lighter, independent missingness.

    Deterministic given ``seed``.
    """
    rng = np.random.RandomState(seed)

    df = pd.DataFrame(
        {
            "age": rng.normal(40, 12, n),
            "income": rng.normal(60000, 15000, n),
            "score": rng.uniform(0, 1, n),
            "category": rng.choice(list("ABCD"), n),
            "city": rng.choice(["NY", "LA", "SF", "CHI"], n),
        }
    )

    df.loc[rng.rand(n) < 0.2, "age"] = np.nan
    df.loc[df["age"].isna() | (rng.rand(n) < 0.1), "income"] = np.nan
    df.loc[rng.rand(n) < 0.15, "score"] = np.nan
    df.loc[rng.rand(n) < 0.10, "category"] = np.nan
    df.loc[rng.rand(n) < 0.05, "city"] = np.nan

    return _to_engine(df, engine)


class Dummy:

    @staticmethod
    def get_univariate_df():
        df = pd.DataFrame({
        'A': np.random.randint(1, 10, size=10),
        'B': np.random.randint(1, 10, size=10),
        'C': np.random.randint(1, 10, size=10),
        'D': np.random.randint(1, 10, size=10),
        'E': np.random.randint(1, 10, size=10),
        'F': np.random.randint(1, 10, size=10)
        })

        missing_indices = np.random.choice(df.index, size=3, replace=False)
        df.loc[missing_indices, 'C'] = np.nan
        return df
    
    @staticmethod
    def get_monotone_df():
        # Create an empty DataFrame
        df = pd.DataFrame(index=range(20), columns=['A', 'B', 'C', 'D', 'E', 'F'])

        # Assigning initial values
        df['A'] = 1
        df['B'] = 2
        df['C'] = 3
        df['D'] = 4
        df['E'] = 5
        df['F'] = 6
        df['G'] = 6

        # Introduce missing values (np.nan) to establish dependencies

        # Random positions for initial None placements that respect the dependencies
        a_missing = np.random.choice(df.index, size=3, replace=False)
        b_missing = np.random.choice(df.index, size=2, replace=False)
        c_missing = np.random.choice(df.index, size=2, replace=False)
        e_missing = np.random.choice(df.index, size=2, replace=False)
        f_missing = np.random.choice(df.index, size=2, replace=False)

        # Place initial missing values
        df.loc[a_missing, 'A'] = np.nan
        df.loc[b_missing, 'B'] = np.nan
        df.loc[c_missing, 'C'] = np.nan
        df.loc[e_missing, 'E'] = np.nan
        df.loc[f_missing, 'F'] = np.nan

        # Enforce dependencies:
        # A -> B, D
        df.loc[df['A'].isna(), ['B', 'D']] = np.nan
        # C -> F (also need to handle A -> B -> C chain reaction)
        df.loc[df['C'].isna(), 'F'] = np.nan
        df.loc[17, "D"] = np.nan

        return df

    @staticmethod
    def get_non_monotone():
        df = pd.DataFrame({
        'A': [None, 2, 3, None],
        'B': [1, None, None, 4],
        'C': [None, None, 3, 4]
        })
        return df
    
    @staticmethod
    def get_mar_df():
        df = pd.DataFrame({
        'A': np.random.randint(0, 100, 100),  # Random integers between 0 and 99
        'B': np.random.normal(50, 10, 100),   # Normally distributed data
        'C': np.random.choice(['X', 'Y', 'Z'], 100),  # Random categorical data
        'D': np.random.randint(0, 100, 100),  # Random integers between 0 and 99
        })
        # Introduce missing values
        # MAR: Missing in 'B' depending on 'A' (e.g., missing if A < 50)
        df.loc[df['A'] < 50, 'B'] = np.nan
        # non-MAR: Missing completely at random in 'A'
        missing_indices = np.random.choice(df.index, size=20, replace=False)  # Randomly pick 20 indices
        df.loc[missing_indices, 'A'] = np.nan
        return df
    

    @staticmethod
    def create_sample_dataframe(num_rows: int=10) -> pd.DataFrame:
        """
        Creates a pandas DataFrame with 3 continuous features, 
        3 categorical (string) features, and 1 datetime feature.
        Each column will have a random number of null values.

        Args:
            num_rows (int): The number of rows in the DataFrame.

        Returns:
            pd.DataFrame: A DataFrame with mixed data types.
        """
        
        # Continuous features
        np.random.seed(42)  # For reproducibility
        continuous_1 = np.random.normal(loc=50, scale=10, size=num_rows)
        continuous_2 = np.random.normal(loc=100, scale=20, size=num_rows)
        continuous_3 = np.random.normal(loc=0, scale=5, size=num_rows)
        
        # Categorical features
        categories = ['A', 'B', 'C']
        categorical_1 = np.random.choice(categories, size=num_rows)
        categorical_2 = np.random.choice(['X', 'Y'], size=num_rows)
        categorical_3 = np.random.choice(['Yes', 'No'], size=num_rows)
        
        # Datetime feature
        datetime_feature = pd.date_range(start='2023-01-01', periods=num_rows, freq='D')
        
        # Create DataFrame
        df = pd.DataFrame({
            'continuous_1': continuous_1,
            'continuous_2': continuous_2,
            'continuous_3': continuous_3,
            'categorical_1': categorical_1,
            'categorical_2': categorical_2,
            'categorical_3': categorical_3,
            'datetime_feature': datetime_feature
        })

        for col in df.columns:
            num_nulls = np.random.randint(1, num_rows)  # Random number of nulls
            null_indices = np.random.choice(df.index, num_nulls, replace=False)  # Random indices for nulls
            df.loc[null_indices, col] = np.nan
        
        return df 
    
    @staticmethod
    def introduce_random_missingness(df, lower_threshold=0.1, upper_threshold=0.3):
        for column in df.columns:
            random_percentage = np.random.uniform(lower_threshold, upper_threshold)
            num_nulls = int(len(df) * random_percentage)
            null_indices = np.random.choice(df.index, size=num_nulls, replace=False)
            df.loc[null_indices, column] = np.nan
        return df
    
    @staticmethod
    def generate_mar_test_data(num_samples=1000, seed=42):
        """
        Generates a synthetic dataset with MAR and MCAR missing patterns.
        
        Args:
            num_samples (int): Number of samples to generate
            seed (int): Random seed for reproducibility
        
        Returns:
            pd.DataFrame: DataFrame with:
            - age: Normally distributed values
            - income: Right-skewed values
            - missing_feature_mar: Feature with MAR missingness (dependent on income)
            - missing_feature_mcar: Feature with MCAR missingness
            - noise: Random noise feature
        """
        np.random.seed(seed)
        
        # Base features
        data = pd.DataFrame({
            'age': np.random.normal(40, 15, num_samples).astype(int),
            'income': np.random.gamma(shape=2, scale=20000, size=num_samples).astype(int),
            'noise': np.random.uniform(0, 1, num_samples)
        })
        
        # Create MAR missingness (dependent on income)
        income_threshold = np.percentile(data['income'], 75)
        mar_missing_mask = data['income'] > income_threshold
        data['missing_feature_mar'] = np.random.normal(0, 1, num_samples)
        data.loc[mar_missing_mask, 'missing_feature_mar'] = np.nan
        
        # Create MCAR missingness (completely random)
        mcar_missing_mask = np.random.rand(num_samples) < 0.3
        data['missing_feature_mcar'] = np.random.normal(0, 1, num_samples)
        data.loc[mcar_missing_mask, 'missing_feature_mcar'] = np.nan
        
        # Add some non-missing related features
        data['age'] = np.clip(data['age'], 18, 100)
        data['income'] = np.clip(data['income'], 20000, 150000)
        
        return data
    
    @staticmethod
    def generate_6_cols(n_rows: int = 100, random_state: int = None) -> pd.DataFrame:
        rng = np.random.RandomState(random_state)
        
        # Base DataFrame
        df = pd.DataFrame({
            "A_no_nulls": rng.normal(size=n_rows),
            "B_some_nulls": rng.normal(size=n_rows),
            "C_no_nulls_int": rng.randint(0, 10, size=n_rows),
            "D_some_nulls_str": rng.choice(["foo", "bar", "baz"], size=n_rows),
            "E_all_nulls": np.nan,
            "F_some_nulls": rng.normal(size=n_rows),
        })
        
        # Introduce ~33% nulls in B_some_nulls
        idx_b = rng.choice(n_rows, size=n_rows // 3, replace=False)
        df.loc[idx_b, "B_some_nulls"] = np.nan
        
        # Introduce ~25% nulls in D_some_nulls_str
        idx_d = rng.choice(n_rows, size=n_rows // 4, replace=False)
        df.loc[idx_d, "D_some_nulls_str"] = None

        # Introduce ~50% nulls in F_some_nulls
        idx_f = rng.choice(n_rows, size=n_rows // 2, replace=False)
        df.loc[idx_f, "F_some_nulls"] = np.nan
        
        return df

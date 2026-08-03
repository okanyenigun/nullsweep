"""Tests for ImputeFactory.create_imputer."""

import pandas as pd
import polars as pl
import pytest

from nullsweep.factory import ImputeFactory


@pytest.fixture
def df_pd():
    return pd.DataFrame({"a": [1.0, None, 3.0, 4.0], "b": [None, 2.0, 3.0, 4.0]})


@pytest.fixture
def df_pl(df_pd):
    return pl.from_pandas(df_pd)


# ===========================================================================
# strategy validation
# ===========================================================================


class TestCreateImpterStrategyValidation:
    def test_none_strategy_raises_type_error(self, df_pd):
        with pytest.raises(TypeError, match="'strategy' must be a string"):
            ImputeFactory().create_imputer(None, df_pd, None, None, None)

    def test_integer_strategy_raises_type_error(self, df_pd):
        with pytest.raises(TypeError, match="'strategy' must be a string"):
            ImputeFactory().create_imputer(42, df_pd, None, None, None)

    def test_list_strategy_raises_type_error(self, df_pd):
        with pytest.raises(TypeError, match="'strategy' must be a string"):
            ImputeFactory().create_imputer(["mean"], df_pd, None, None, None)

    def test_empty_string_raises_value_error(self, df_pd):
        with pytest.raises(ValueError, match="must not be an empty string"):
            ImputeFactory().create_imputer("", df_pd, None, None, None)

    def test_whitespace_string_raises_value_error(self, df_pd):
        with pytest.raises(ValueError, match="must not be an empty string"):
            ImputeFactory().create_imputer("   ", df_pd, None, None, None)

    def test_unknown_strategy_raises_runtime_error(self, df_pd):
        with pytest.raises(RuntimeError, match="Unsupported strategy"):
            ImputeFactory().create_imputer("nonexistent", df_pd, None, None, None)


# ===========================================================================
# strategy_params validation
# ===========================================================================


class TestCreateImpterStrategyParamsValidation:
    def test_string_strategy_params_raises_type_error(self, df_pd):
        with pytest.raises(TypeError, match="'strategy_params' must be a dict"):
            ImputeFactory().create_imputer("mean", df_pd, None, None, "bad_params")

    def test_list_strategy_params_raises_type_error(self, df_pd):
        with pytest.raises(TypeError, match="'strategy_params' must be a dict"):
            ImputeFactory().create_imputer("mean", df_pd, None, None, [1, 2])

    def test_int_strategy_params_raises_type_error(self, df_pd):
        with pytest.raises(TypeError, match="'strategy_params' must be a dict"):
            ImputeFactory().create_imputer("mean", df_pd, None, None, 5)

    def test_none_strategy_params_is_accepted(self, df_pd):
        op = ImputeFactory().create_imputer("mean", df_pd, None, None, None)
        assert op is not None

    def test_valid_dict_strategy_params_is_accepted(self, df_pd):
        op = ImputeFactory().create_imputer("mean", df_pd, None, None, {})
        assert op is not None


# ===========================================================================
# happy path
# ===========================================================================


class TestCreateImpterHappyPath:
    def test_returns_handler_for_mean(self, df_pd):
        from nullsweep.bases.handler import AHandler

        op = ImputeFactory().create_imputer("mean", df_pd, None, None, None)
        assert hasattr(op, "fit_transform")

    def test_returns_handler_for_median(self, df_pd):
        op = ImputeFactory().create_imputer("median", df_pd, None, None, None)
        assert op is not None

    def test_returns_handler_for_auto(self, df_pd):
        op = ImputeFactory().create_imputer("auto", df_pd, None, None, None)
        assert op is not None

    def test_with_column_specified(self, df_pd):
        op = ImputeFactory().create_imputer("mean", df_pd, "a", None, None)
        assert op is not None

    def test_polars_df_dispatches_correctly(self, df_pl):
        op = ImputeFactory().create_imputer("mean", df_pl, None, None, None)
        assert op is not None

    def test_constant_strategy_with_fill_value(self, df_pd):
        op = ImputeFactory().create_imputer("constant", df_pd, None, 0.0, None)
        assert op is not None

    def test_all_registered_strategies_accepted(self, df_pd):
        """Smoke-test: every registered strategy name resolves to a handler."""
        factory = ImputeFactory()
        for strat in factory._methods:
            try:
                op = factory.create_imputer(strat, df_pd, None, None, None)
                assert op is not None
            except Exception as exc:
                pytest.fail(f"Strategy '{strat}' raised unexpectedly: {exc}")

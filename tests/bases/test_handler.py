"""Tests for the abstract base handler ``nullsweep.bases.handler.AHandler``.

An abstract base has two testable contracts: the ABC machinery (it cannot be
instantiated, and subclasses must implement the abstract methods) and the
concrete template method ``fit_transform`` (it must call ``fit`` then
``transform`` and return the transform result).
"""
import pandas as pd
import pytest

from nullsweep.bases.handler import AHandler


class SpyHandler(AHandler):
    """A minimal concrete handler that records how it is called, so tests can
    assert the ``fit_transform`` template-method behavior."""

    def __init__(self):
        self.calls = []
        self.fit_arg = None
        self.transform_arg = None

    def fit(self, df):
        self.calls.append("fit")
        self.fit_arg = df
        return self

    def transform(self, df):
        self.calls.append("transform")
        self.transform_arg = df
        # Return a recognizably transformed frame so the caller can tell this
        # value (not fit's) is what propagates out of fit_transform.
        return df.assign(transformed=True)


# --- ABC machinery -----------------------------------------------------------

def test_ahandler_cannot_be_instantiated_directly():
    with pytest.raises(TypeError):
        AHandler()


def test_subclass_missing_transform_cannot_be_instantiated():
    class OnlyFit(AHandler):
        def fit(self, df):
            return self

    with pytest.raises(TypeError):
        OnlyFit()


def test_subclass_missing_fit_cannot_be_instantiated():
    class OnlyTransform(AHandler):
        def transform(self, df):
            return df

    with pytest.raises(TypeError):
        OnlyTransform()


def test_complete_subclass_is_an_ahandler():
    handler = SpyHandler()
    assert isinstance(handler, AHandler)


# --- fit_transform template method -------------------------------------------

def test_fit_transform_calls_fit_then_transform(complete_df):
    handler = SpyHandler()
    handler.fit_transform(complete_df)
    assert handler.calls == ["fit", "transform"]


def test_fit_transform_passes_same_frame_to_both(complete_df):
    handler = SpyHandler()
    handler.fit_transform(complete_df)
    assert handler.fit_arg is complete_df
    assert handler.transform_arg is complete_df


def test_fit_transform_returns_transform_output(complete_df):
    handler = SpyHandler()
    result = handler.fit_transform(complete_df)
    # The transform result (with the added column) is what propagates out.
    assert "transformed" in result.columns
    assert result["transformed"].all()


def test_fit_transform_does_not_mutate_input(complete_df):
    handler = SpyHandler()
    before = complete_df.copy()
    handler.fit_transform(complete_df)
    pd.testing.assert_frame_equal(complete_df, before)

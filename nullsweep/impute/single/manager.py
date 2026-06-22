"""
Backward-compatible imports for single-column pandas imputation.

The public API routes through ``SimpleImputeFactory``. This module remains as a
thin shim for older imports without eagerly importing optional dataframe
engines.
"""

from .pandas_engine.manager import SingleImputationPandas


SingleImputer = SingleImputationPandas
SingleImputationManager = SingleImputationPandas


__all__ = ["SingleImputationPandas", "SingleImputer", "SingleImputationManager"]

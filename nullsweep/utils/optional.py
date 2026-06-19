from importlib import import_module
from typing import Any


EXTRA_INSTALL_COMMANDS = {
    "polars": "pip install 'nullsweep[polars]'",
    "dask": "pip install 'nullsweep[dask]'",
    "spark": "pip install 'nullsweep[spark]'",
    "ml": "pip install 'nullsweep[ml]'",
    "stats": "pip install 'nullsweep[stats]'",
    "viz": "pip install 'nullsweep[viz]'",
}


def optional_dependency_message(extra: str, feature: str) -> str:
    install_command = EXTRA_INSTALL_COMMANDS.get(extra, f"pip install 'nullsweep[{extra}]'")
    return (
        f"{feature} requires optional dependencies for the '{extra}' extra. "
        f"Install them with `{install_command}`."
    )


def import_optional_module(module_path: str, extra: str, feature: str) -> Any:
    try:
        return import_module(module_path)
    except ImportError as exc:
        if extra == "pandas":
            raise
        raise ImportError(optional_dependency_message(extra, feature)) from exc


def import_optional_class(module_path: str, class_name: str, extra: str, feature: str) -> Any:
    module = import_optional_module(module_path, extra, feature)
    return getattr(module, class_name)

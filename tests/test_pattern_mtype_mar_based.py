import pandas as pd
import pytest
from unittest.mock import MagicMock, patch

from nullsweep.patterns.mtype.mar_based import (
    MAR_EVIDENCE,
    UNDETERMINED,
    MarBasedDetection,
)


@pytest.fixture
def dataframes():
    return {
        "df_missing": pd.DataFrame({
            "A": [1, None, 3, None],
            "B": [10, 20, 30, 40],
        }),
        "df_no_missing": pd.DataFrame({
            "A": [1, 2, 3, 4],
            "B": [10, 20, 30, 40],
        }),
        "df_empty": pd.DataFrame(),
    }


@pytest.fixture
def mock_detector_class():
    with patch("nullsweep.patterns.mtype.mar_based.import_optional_class") as importer:
        detector_instance = MagicMock()
        detector_class = MagicMock(return_value=detector_instance)
        importer.return_value = detector_class
        yield detector_instance, detector_class, importer


def test_decide_logistic_mar_evidence(dataframes, mock_detector_class):
    detector_instance, detector_class, importer = mock_detector_class
    detector_instance.detect_pattern.return_value = (True, {"B": True})

    detector = MarBasedDetection()
    pattern, data = detector.decide("logistic", dataframes["df_missing"], "A")

    assert pattern == MAR_EVIDENCE
    assert data == {"B": True}
    importer.assert_called_once_with(
        "nullsweep.patterns.mar.pandas_lr",
        "MarLRPandas",
        "stats",
        "MAR detection",
    )
    detector_class.assert_called_once_with(dataframes["df_missing"], "A")


def test_decide_logistic_undetermined_when_no_evidence(dataframes, mock_detector_class):
    detector_instance, _, _ = mock_detector_class
    detector_instance.detect_pattern.return_value = (False, {"B": False})

    detector = MarBasedDetection()
    pattern, data = detector.decide("logistic", dataframes["df_missing"], "A")

    assert pattern == UNDETERMINED
    assert data == {"B": False}


def test_decide_unsupported_method(dataframes):
    detector = MarBasedDetection()
    with pytest.raises(ValueError, match="Unsupported method 'unsupported'. Supported methods are: \\['logistic'\\]"):
        detector.decide("unsupported", dataframes["df_missing"], "A")


def test_decide_no_missing_data_is_not_reported_as_mcar(dataframes, mock_detector_class):
    detector_instance, _, _ = mock_detector_class
    detector_instance.detect_pattern.return_value = (False, {"B": False})

    detector = MarBasedDetection()
    pattern, data = detector.decide("logistic", dataframes["df_no_missing"], "A")

    assert pattern == UNDETERMINED
    assert data == {"B": False}


def test_decide_empty_dataframe_is_not_reported_as_mcar(dataframes, mock_detector_class):
    detector_instance, _, _ = mock_detector_class
    detector_instance.detect_pattern.return_value = (False, {})

    detector = MarBasedDetection()
    pattern, data = detector.decide("logistic", dataframes["df_empty"], "A")

    assert pattern == UNDETERMINED
    assert data == {}

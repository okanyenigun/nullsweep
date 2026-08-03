import numpy as np
from abc import ABC, abstractmethod
from typing import Any, Dict, Tuple, Union
from ...config import DataType


class ADataFramePatternDetector(ABC):
    """
    Abstract class to detect patterns of missing data in a DataFrame.

    Attributes:
        df (DataType): The DataFrame containing the data.
    """

    def __init__(self, df: DataType):
        if df is None:
            raise TypeError("'df' must not be None.")
        self.df = df

    def detect_pattern(self) -> Tuple[str, Dict[str, Any]]:
        """
        Detects the overall pattern of missing data in the DataFrame.

        Returns:
            Tuple[str, Dict[str, Any]]: A tuple containing the detected pattern type and details.
        """
        univariate = self.detect_univariate()
        if univariate is not None:
            return "univariate", {"column": univariate}

        monotone, monotone_matrix = self.detect_monotone()
        if monotone:
            return "monotone", {"matrix": monotone_matrix}

        return "non-monotone", {}

    @abstractmethod
    def detect_univariate(self) -> Union[str, None]:
        """
        Detects if there is a univariate pattern of missing data.

        Returns:
            Union[str, None]: The column with univariate missing pattern or None if no such pattern is found.
        """
        pass

    @abstractmethod
    def detect_monotone(self) -> Tuple[bool, DataType]:
        """
        Detects if there is a monotone pattern of missing data.

        Returns:
            Tuple[bool, DataType]: A boolean indicating if a monotone pattern is found and the corresponding monotone matrix.
        """
        pass

    @staticmethod
    def _monotone_implications(mask: np.ndarray) -> Tuple[np.ndarray, bool]:
        """
        Vectorized monotone-missingness analysis over a boolean missingness mask.

        Args:
            mask (np.ndarray): Boolean array of shape ``(n_rows, k)`` where True
                marks a missing cell. Columns must already be restricted to those
                that contain at least one missing value, in their original order.

        Returns:
            Tuple[np.ndarray, bool]: the ``k x k`` implication matrix where
            ``implication[i, j]`` is True when column ``i``'s missing rows are a
            subset of column ``j``'s (i.e. "i missing implies j missing"), with a
            False diagonal; and whether the columns form a single monotone chain.

        The implication matrix is computed with one boolean matrix product
        (``conflict = mask.T @ ~mask``) rather than an ``O(k^2)`` Python loop:
        ``conflict[i, j]`` counts rows where ``i`` is missing but ``j`` is
        observed, so the implication holds exactly when that count is zero.
        Monotonicity is then decided from the missing-count-ordered consecutive
        chain alone.
        """
        mask = np.asarray(mask, dtype=bool)
        if mask.ndim != 2:
            raise ValueError(f"'mask' must be a 2-dimensional array, got {mask.ndim}d.")
        k = mask.shape[1]

        conflict = mask.T.astype(np.int64) @ (~mask).astype(np.int64)
        implication = conflict == 0
        np.fill_diagonal(implication, False)

        if k < 2:
            return implication, False

        counts = mask.sum(axis=0)
        order = sorted(range(k), key=lambda i: (int(counts[i]), i))
        monotone = all(bool(implication[order[i], order[i + 1]]) for i in range(k - 1))

        return implication, monotone

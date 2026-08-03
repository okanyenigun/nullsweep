import warnings

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings(
    "ignore", category=RuntimeWarning, message="overflow encountered in exp"
)
warnings.filterwarnings(
    "ignore", category=RuntimeWarning, message="divide by zero encountered in log"
)

try:
    from statsmodels.tools.sm_exceptions import ConvergenceWarning
except ImportError:
    ConvergenceWarning = None

if ConvergenceWarning is not None:
    warnings.filterwarnings("ignore", category=ConvergenceWarning)

try:
    from statsmodels.tools.sm_exceptions import PerfectSeparationWarning
except ImportError:
    PerfectSeparationWarning = None

if PerfectSeparationWarning is not None:
    warnings.filterwarnings("ignore", category=PerfectSeparationWarning)

from .api import *

__version__ = "1.0.0"

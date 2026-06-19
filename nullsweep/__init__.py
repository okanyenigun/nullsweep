import warnings
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=RuntimeWarning, message="overflow encountered in exp")
warnings.filterwarnings("ignore", category=RuntimeWarning, message="divide by zero encountered in log")
warnings.filterwarnings("ignore", category=UserWarning, module="dask_glm")

try:
    from statsmodels.tools.sm_exceptions import ConvergenceWarning
except ImportError:
    ConvergenceWarning = None

if ConvergenceWarning is not None:
    warnings.filterwarnings("ignore", category=ConvergenceWarning)

from .api import *

__version__ = '0.6.0'

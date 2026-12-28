"""PMSM dq trung bình: PI ZPE và SMC lớp biên, không cần MATLAB."""

from .metrics import calculate_metrics
from .parameters import Parameters
from .simulation import Trace, simulate

__version__ = "1.0.0"
__all__ = ["Parameters", "Trace", "calculate_metrics", "simulate"]

"""
Paper Trading Module

Simulates live trading without real money for strategy validation.
"""

from .engine import PaperTradingEngine
from .data_stream import DataStream
from .executor import PaperExecutor
from .tracker import PerformanceTracker
from .dashboard import TradingDashboard

__all__ = [
    'PaperTradingEngine',
    'DataStream',
    'PaperExecutor',
    'PerformanceTracker',
    'TradingDashboard'
]
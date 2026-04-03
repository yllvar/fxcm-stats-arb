"""
Backtesting Module

Production-ready backtesting and walk-forward analysis for statistical arbitrage.
"""

from .engine import BacktestEngine, BacktestConfig, BacktestResult, Trade
from .walk_forward import WalkForwardAnalyzer, WalkForwardConfig, WalkForwardResult
from .metrics import PerformanceMetrics
from .visualizer import BacktestVisualizer

__all__ = [
    'BacktestEngine',
    'BacktestConfig', 
    'BacktestResult',
    'Trade',
    'WalkForwardAnalyzer',
    'WalkForwardConfig',
    'WalkForwardResult',
    'PerformanceMetrics',
    'BacktestVisualizer'
]
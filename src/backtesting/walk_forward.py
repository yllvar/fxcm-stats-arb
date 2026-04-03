"""
Walk-Forward Analysis Framework

Implements robust out-of-sample testing with:
- Rolling window optimization
- In-sample training / Out-of-sample testing
- Parameter stability analysis
- Performance degradation detection
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from itertools import product

from .engine import BacktestEngine, BacktestConfig, BacktestResult

logger = logging.getLogger(__name__)


@dataclass
class WalkForwardConfig:
    """Walk-forward analysis configuration"""
    
    # Data split
    train_size: int = 500  # Bars for training
    test_size: int = 100   # Bars for testing
    step_size: int = 50    # Step between windows
    
    # Optimization
    optimize_params: bool = True
    param_grid: Dict = field(default_factory=lambda: {
        'lookback_period': [10, 15, 20, 25],
        'entry_threshold': [1.8, 2.0, 2.2, 2.5],
        'exit_threshold': [0.3, 0.4, 0.5, 0.6],
        'min_correlation': [0.6, 0.65, 0.7]
    })
    
    # Validation
    min_trades_per_window: int = 10
    min_win_rate: float = 0.45
    min_profit_factor: float = 0.8


@dataclass
class WindowResult:
    """Results for a single walk-forward window"""
    
    window_id: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    
    # Optimal parameters
    best_params: Dict
    optimization_score: float
    
    # In-sample (training) results
    train_result: BacktestResult
    
    # Out-of-sample (testing) results
    test_result: BacktestResult
    
    # Performance metrics
    oos_win_rate: float = 0.0
    oos_profit_factor: float = 0.0
    oos_sharpe: float = 0.0
    oos_drawdown: float = 0.0


@dataclass
class WalkForwardResult:
    """Complete walk-forward analysis results"""
    
    # Configuration
    config: WalkForwardConfig
    
    # Window results
    windows: List[WindowResult] = field(default_factory=list)
    
    # Aggregate metrics
    total_windows: int = 0
    profitable_windows: int = 0
    profitable_windows_pct: float = 0.0
    
    # Performance degradation
    avg_is_win_rate: float = 0.0
    avg_oos_win_rate: float = 0.0
    win_rate_degradation: float = 0.0
    
    avg_is_profit_factor: float = 0.0
    avg_oos_profit_factor: float = 0.0
    profit_factor_degradation: float = 0.0
    
    # Parameter stability
    param_stability: Dict = field(default_factory=dict)
    
    # Combined equity curve
    combined_equity: List[float] = field(default_factory=list)
    combined_trades: List = field(default_factory=list)


class WalkForwardAnalyzer:
    """
    Walk-forward analysis for robust strategy validation
    """
    
    def __init__(self, config: WalkForwardConfig = None):
        """
        Initialize walk-forward analyzer
        
        Args:
            config: Walk-forward configuration
        """
        self.config = config or WalkForwardConfig()
        self.engine = BacktestEngine()
    
    def run(self, eurusd_data: pd.DataFrame, 
            gbpusd_data: pd.DataFrame) -> WalkForwardResult:
        """
        Run walk-forward analysis
        
        Args:
            eurusd_data: EUR/USD OHLCV data
            gbpusd_data: GBP/USD OHLCV data
            
        Returns:
            WalkForwardResult with comprehensive analysis
        """
        
        logger.info("Starting walk-forward analysis...")
        
        # Merge data
        df = self._merge_data(eurusd_data, gbpusd_data)
        if df is None or len(df) < self.config.train_size + self.config.test_size:
            logger.error("Insufficient data for walk-forward analysis")
            return WalkForwardResult(config=self.config)
        
        # Calculate windows
        windows = self._calculate_windows(df)
        logger.info(f"Created {len(windows)} walk-forward windows")
        
        # Run analysis for each window
        window_results = []
        combined_equity = []
        combined_trades = []
        
        for i, (train_start, train_end, test_start, test_end) in enumerate(windows):
            logger.info(f"Processing window {i+1}/{len(windows)}")
            
            # Split data
            train_eurusd = eurusd_data.loc[train_start:train_end]
            train_gbpusd = gbpusd_data.loc[train_start:train_end]
            test_eurusd = eurusd_data.loc[test_start:test_end]
            test_gbpusd = gbpusd_data.loc[test_start:test_end]
            
            # Optimize parameters (in-sample)
            best_params, opt_score = self._optimize_parameters(
                train_eurusd, train_gbpusd
            )
            
            # Run in-sample backtest
            train_config = self._create_config(best_params)
            train_engine = BacktestEngine(train_config)
            train_result = train_engine.run(train_eurusd, train_gbpusd)
            
            # Run out-of-sample backtest with same parameters
            test_engine = BacktestEngine(train_config)
            test_result = test_engine.run(test_eurusd, test_gbpusd)
            
            # Create window result
            window_result = WindowResult(
                window_id=i,
                train_start=train_start,
                train_end=train_end,
                test_start=test_start,
                test_end=test_end,
                best_params=best_params,
                optimization_score=opt_score,
                train_result=train_result,
                test_result=test_result,
                oos_win_rate=test_result.win_rate,
                oos_profit_factor=test_result.profit_factor,
                oos_sharpe=test_result.sharpe_ratio,
                oos_drawdown=test_result.max_drawdown_pct
            )
            
            window_results.append(window_result)
            
            # Add to combined equity
            if test_result.equity_curve:
                combined_equity.extend(test_result.equity_curve)
                combined_trades.extend(test_result.trades)
        
        # Calculate aggregate metrics
        result = self._calculate_aggregate_results(window_results, combined_equity, combined_trades)
        
        logger.info(f"Walk-forward analysis complete: {result.profitable_windows}/{result.total_windows} "
                   f"profitable windows ({result.profitable_windows_pct:.1f}%)")
        
        return result
    
    def _merge_data(self, eurusd: pd.DataFrame, gbpusd: pd.DataFrame) -> Optional[pd.DataFrame]:
        """Merge EUR/USD and GBP/USD data"""
        
        try:
            # Ensure datetime index
            if 'datetime' in eurusd.columns:
                eurusd = eurusd.set_index('datetime')
            if 'datetime' in gbpusd.columns:
                gbpusd = gbpusd.set_index('datetime')
            
            # Merge
            df = pd.merge(
                eurusd[['close']].add_prefix('eurusd_'),
                gbpusd[['close']].add_prefix('gbpusd_'),
                left_index=True,
                right_index=True,
                how='inner'
            )
            
            return df
            
        except Exception as e:
            logger.error(f"Error merging data: {e}")
            return None
    
    def _calculate_windows(self, df: pd.DataFrame) -> List[Tuple]:
        """Calculate walk-forward windows"""
        
        windows = []
        total_bars = len(df)
        
        start_idx = 0
        while start_idx + self.config.train_size + self.config.test_size <= total_bars:
            # Train window
            train_start = df.index[start_idx]
            train_end = df.index[start_idx + self.config.train_size - 1]
            
            # Test window
            test_start = df.index[start_idx + self.config.train_size]
            test_end_idx = min(start_idx + self.config.train_size + self.config.test_size - 1, total_bars - 1)
            test_end = df.index[test_end_idx]
            
            windows.append((train_start, train_end, test_start, test_end))
            
            # Step forward
            start_idx += self.config.step_size
        
        return windows
    
    def _optimize_parameters(self, train_eurusd: pd.DataFrame, 
                            train_gbpusd: pd.DataFrame) -> Tuple[Dict, float]:
        """Optimize parameters on training data"""
        
        if not self.config.optimize_params:
            # Return default parameters
            return {
                'lookback_period': 15,
                'entry_threshold': 2.2,
                'exit_threshold': 0.4,
                'min_correlation': 0.65
            }, 0.0
        
        # Generate parameter combinations
        param_names = list(self.config.param_grid.keys())
        param_values = list(self.config.param_grid.values())
        param_combinations = list(product(*param_values))
        
        best_score = -float('inf')
        best_params = {}
        
        # Limit combinations for speed
        max_combinations = min(50, len(param_combinations))
        sample_combinations = np.random.choice(
            len(param_combinations), 
            size=max_combinations, 
            replace=False
        )
        
        for idx in sample_combinations:
            combo = param_combinations[idx]
            params = dict(zip(param_names, combo))
            
            # Create config and run backtest
            config = self._create_config(params)
            engine = BacktestEngine(config)
            result = engine.run(train_eurusd, train_gbpusd)
            
            # Calculate score
            score = self._calculate_optimization_score(result)
            
            if score > best_score:
                best_score = score
                best_params = params
        
        return best_params, best_score
    
    def _create_config(self, params: Dict) -> BacktestConfig:
        """Create BacktestConfig from parameters"""
        
        return BacktestConfig(
            lookback_period=params.get('lookback_period', 15),
            entry_threshold=params.get('entry_threshold', 2.2),
            exit_threshold=params.get('exit_threshold', 0.4),
            min_correlation=params.get('min_correlation', 0.65)
        )
    
    def _calculate_optimization_score(self, result: BacktestResult) -> float:
        """Calculate optimization score for parameter selection"""
        
        if result.total_trades < self.config.min_trades_per_window:
            return -100
        
        if result.win_rate < self.config.min_win_rate:
            return -100
        
        if result.profit_factor < self.config.min_profit_factor:
            return -100
        
        # Weighted score
        score = (
            result.win_rate * 0.3 +
            min(result.profit_factor, 3.0) / 3.0 * 0.3 +
            min(result.sharpe_ratio, 5.0) / 5.0 * 0.2 +
            (1 - result.max_drawdown_pct) * 0.2
        )
        
        return score
    
    def _calculate_aggregate_results(self, window_results: List[WindowResult],
                                    combined_equity: List[float],
                                    combined_trades: List) -> WalkForwardResult:
        """Calculate aggregate walk-forward results"""
        
        if not window_results:
            return WalkForwardResult(config=self.config)
        
        # Basic metrics
        total_windows = len(window_results)
        profitable_windows = sum(1 for w in window_results if w.test_result.net_profit > 0)
        profitable_windows_pct = profitable_windows / total_windows if total_windows > 0 else 0
        
        # In-sample metrics
        is_win_rates = [w.train_result.win_rate for w in window_results if w.train_result.total_trades > 0]
        is_profit_factors = [w.train_result.profit_factor for w in window_results 
                           if w.train_result.total_trades > 0 and w.train_result.profit_factor < 10]
        
        avg_is_win_rate = np.mean(is_win_rates) if is_win_rates else 0
        avg_is_profit_factor = np.mean(is_profit_factors) if is_profit_factors else 0
        
        # Out-of-sample metrics
        oos_win_rates = [w.oos_win_rate for w in window_results if w.test_result.total_trades > 0]
        oos_profit_factors = [w.oos_profit_factor for w in window_results 
                            if w.test_result.total_trades > 0 and w.oos_profit_factor < 10]
        
        avg_oos_win_rate = np.mean(oos_win_rates) if oos_win_rates else 0
        avg_oos_profit_factor = np.mean(oos_profit_factors) if oos_profit_factors else 0
        
        # Degradation metrics
        win_rate_degradation = avg_is_win_rate - avg_oos_win_rate
        profit_factor_degradation = avg_is_profit_factor - avg_oos_profit_factor
        
        # Parameter stability
        param_stability = self._calculate_param_stability(window_results)
        
        return WalkForwardResult(
            config=self.config,
            windows=window_results,
            total_windows=total_windows,
            profitable_windows=profitable_windows,
            profitable_windows_pct=profitable_windows_pct,
            avg_is_win_rate=avg_is_win_rate,
            avg_oos_win_rate=avg_oos_win_rate,
            win_rate_degradation=win_rate_degradation,
            avg_is_profit_factor=avg_is_profit_factor,
            avg_oos_profit_factor=avg_oos_profit_factor,
            profit_factor_degradation=profit_factor_degradation,
            param_stability=param_stability,
            combined_equity=combined_equity,
            combined_trades=combined_trades
        )
    
    def _calculate_param_stability(self, window_results: List[WindowResult]) -> Dict:
        """Calculate parameter stability across windows"""
        
        param_values = {}
        
        for window in window_results:
            for param, value in window.best_params.items():
                if param not in param_values:
                    param_values[param] = []
                param_values[param].append(value)
        
        stability = {}
        for param, values in param_values.items():
            stability[param] = {
                'mean': np.mean(values),
                'std': np.std(values),
                'min': np.min(values),
                'max': np.max(values),
                'cv': np.std(values) / np.mean(values) if np.mean(values) != 0 else 0
            }
        
        return stability
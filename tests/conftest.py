"""
Pytest Configuration and Shared Fixtures

Common fixtures for all test modules.
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


# ============================================================================
# Data Fixtures
# ============================================================================

@pytest.fixture
def sample_timestamps():
    """Generate sample timestamps for H1 data"""
    start = datetime(2025, 1, 1, 0, 0, 0)
    return pd.date_range(start=start, periods=500, freq='H')


@pytest.fixture
def sample_eurusd_data(sample_timestamps):
    """Generate sample EUR/USD OHLCV data"""
    np.random.seed(42)
    
    # Generate realistic price movement
    n = len(sample_timestamps)
    base_price = 1.0800
    returns = np.random.normal(0.0001, 0.0005, n)
    prices = base_price * np.exp(np.cumsum(returns))
    
    # Generate OHLCV
    data = pd.DataFrame({
        'datetime': sample_timestamps,
        'open': prices * (1 + np.random.uniform(-0.0002, 0.0002, n)),
        'high': prices * (1 + np.abs(np.random.normal(0, 0.0003, n))),
        'low': prices * (1 - np.abs(np.random.normal(0, 0.0003, n))),
        'close': prices,
        'volume': np.random.randint(1000, 10000, n)
    })
    data.set_index('datetime', inplace=True)
    return data


@pytest.fixture
def sample_gbpusd_data(sample_timestamps):
    """Generate sample GBP/USD OHLCV data with correlation to EUR/USD"""
    np.random.seed(43)
    
    # Generate correlated price movement
    n = len(sample_timestamps)
    base_price = 1.2700
    returns = np.random.normal(0.00005, 0.0006, n)
    prices = base_price * np.exp(np.cumsum(returns))
    
    # Generate OHLCV
    data = pd.DataFrame({
        'datetime': sample_timestamps,
        'open': prices * (1 + np.random.uniform(-0.0002, 0.0002, n)),
        'high': prices * (1 + np.abs(np.random.normal(0, 0.0004, n))),
        'low': prices * (1 - np.abs(np.random.normal(0, 0.0004, n))),
        'close': prices,
        'volume': np.random.randint(800, 8000, n)
    })
    data.set_index('datetime', inplace=True)
    return data


@pytest.fixture
def correlated_data(sample_timestamps):
    """Generate highly correlated EUR/USD and GBP/USD data"""
    np.random.seed(44)
    
    n = len(sample_timestamps)
    
    # Common factor
    common = np.cumsum(np.random.normal(0, 0.001, n))
    
    # EUR/USD
    eurusd_base = 1.0800
    eurusd_returns = 0.7 * common + 0.3 * np.random.normal(0, 0.0005, n)
    eurusd_prices = eurusd_base * np.exp(np.cumsum(eurusd_returns))
    
    # GBP/USD (correlated)
    gbpusd_base = 1.2700
    gbpusd_returns = 0.65 * common + 0.35 * np.random.normal(0, 0.0006, n)
    gbpusd_prices = gbpusd_base * np.exp(np.cumsum(gbpusd_returns))
    
    eurusd = pd.DataFrame({
        'open': eurusd_prices * 0.9998,
        'high': eurusd_prices * 1.0003,
        'low': eurusd_prices * 0.9997,
        'close': eurusd_prices,
        'volume': np.random.randint(1000, 10000, n)
    }, index=sample_timestamps)
    
    gbpusd = pd.DataFrame({
        'open': gbpusd_prices * 0.9998,
        'high': gbpusd_prices * 1.0004,
        'low': gbpusd_prices * 0.9996,
        'close': gbpusd_prices,
        'volume': np.random.randint(800, 8000, n)
    }, index=sample_timestamps)
    
    return {'EURUSD': eurusd, 'GBPUSD': gbpusd}


@pytest.fixture
def low_correlation_data(sample_timestamps):
    """Generate low correlation data (not suitable for pairs trading)"""
    np.random.seed(45)
    
    n = len(sample_timestamps)
    
    # Independent random walks
    eurusd_prices = 1.0800 * np.exp(np.cumsum(np.random.normal(0, 0.001, n)))
    gbpusd_prices = 1.2700 * np.exp(np.cumsum(np.random.normal(0, 0.001, n)))
    
    eurusd = pd.DataFrame({
        'open': eurusd_prices * 0.9998,
        'high': eurusd_prices * 1.0003,
        'low': eurusd_prices * 0.9997,
        'close': eurusd_prices,
        'volume': np.random.randint(1000, 10000, n)
    }, index=sample_timestamps)
    
    gbpusd = pd.DataFrame({
        'open': gbpusd_prices * 0.9998,
        'high': gbpusd_prices * 1.0004,
        'low': gbpusd_prices * 0.9996,
        'close': gbpusd_prices,
        'volume': np.random.randint(800, 8000, n)
    }, index=sample_timestamps)
    
    return {'EURUSD': eurusd, 'GBPUSD': gbpusd}


@pytest.fixture
def empty_data():
    """Empty DataFrame for edge case testing"""
    return pd.DataFrame(columns=['open', 'high', 'low', 'close', 'volume'])


@pytest.fixture
def single_bar_data():
    """Single bar of data for edge case testing"""
    return pd.DataFrame({
        'open': [1.0800],
        'high': [1.0810],
        'low': [1.0790],
        'close': [1.0805],
        'volume': [5000]
    }, index=[datetime(2025, 1, 1, 0, 0, 0)])


@pytest.fixture
def market_data_dict(correlated_data):
    """Market data in strategy input format"""
    return {
        'EUR/USD': correlated_data['EURUSD'],
        'GBP/USD': correlated_data['GBPUSD']
    }


# ============================================================================
# Strategy Fixtures
# ============================================================================

@pytest.fixture
def default_strategy_params():
    """Default strategy parameters (entry_confirmation disabled for backward compatibility)"""
    return {
        'lookback_period': 15,
        'entry_threshold': 2.2,
        'exit_threshold': 0.4,
        'stop_loss_threshold': 3.0,
        'min_correlation': 0.65,
        'entry_confirmation_bars': 0,  # Disabled for unit tests
        'min_holding_bars': 0,         # Disabled for unit tests
        'use_trailing_stop': False     # Disabled for unit tests
    }


@pytest.fixture
def strategy(default_strategy_params):
    """Create strategy instance with default parameters (no confirmation/holding filters)"""
    from src.strategy.statistical_arb import StatisticalArbitrageStrategy
    return StatisticalArbitrageStrategy(**default_strategy_params)


@pytest.fixture
def strategy_with_confirmation():
    """Create strategy with entry confirmation and minimum holding enabled"""
    from src.strategy.statistical_arb import StatisticalArbitrageStrategy
    return StatisticalArbitrageStrategy(
        lookback_period=15,
        entry_threshold=2.2,
        exit_threshold=0.4,
        stop_loss_threshold=3.0,
        min_correlation=0.65,
        entry_confirmation_bars=2,   # Need 2 bars of extreme Z
        min_holding_bars=3,          # Hold at least 3 bars
        use_trailing_stop=True       # Use trailing stop
    )


@pytest.fixture
def aggressive_strategy():
    """Strategy with aggressive parameters (no confirmation)"""
    from src.strategy.statistical_arb import StatisticalArbitrageStrategy
    return StatisticalArbitrageStrategy(
        lookback_period=10,
        entry_threshold=1.5,
        exit_threshold=0.2,
        stop_loss_threshold=2.5,
        min_correlation=0.5,
        entry_confirmation_bars=0,
        min_holding_bars=0,
        use_trailing_stop=False
    )


@pytest.fixture
def conservative_strategy():
    """Strategy with conservative parameters (no confirmation)"""
    from src.strategy.statistical_arb import StatisticalArbitrageStrategy
    return StatisticalArbitrageStrategy(
        lookback_period=30,
        entry_threshold=3.0,
        exit_threshold=0.8,
        stop_loss_threshold=4.0,
        min_correlation=0.75,
        entry_confirmation_bars=0,
        min_holding_bars=0,
        use_trailing_stop=False
    )


# ============================================================================
# Risk Manager Fixtures
# ============================================================================

@pytest.fixture
def default_risk_params():
    """Default risk manager parameters"""
    return {
        'max_daily_loss_pct': 0.03,
        'max_weekly_loss_pct': 0.05,
        'max_drawdown_pct': 0.10,
        'max_position_size_pct': 0.10,
        'initial_capital': 10000
    }


@pytest.fixture
def risk_manager(default_risk_params):
    """Create risk manager with default parameters"""
    from src.risk.risk_manager import RiskManager
    return RiskManager(**default_risk_params)


@pytest.fixture
def small_risk_manager():
    """Risk manager with small capital for testing"""
    from src.risk.risk_manager import RiskManager
    return RiskManager(
        max_daily_loss_pct=0.02,
        max_weekly_loss_pct=0.03,
        max_drawdown_pct=0.05,
        max_position_size_pct=0.05,
        initial_capital=1000
    )


# ============================================================================
# Backtest Fixtures
# ============================================================================

@pytest.fixture
def backtest_config():
    """Default backtest configuration"""
    from src.backtesting.engine import BacktestConfig
    return BacktestConfig(
        initial_capital=10000,
        position_size_pct=0.10,
        max_positions=2,
        spread_pips=1.0,  # FXCM Standard EUR/USD spread
        commission_per_lot=0.0,  # No commission on Standard Account
        slippage_pips=0.5,
        max_daily_loss_pct=0.03,
        max_drawdown_pct=0.10,
        stop_loss_zscore=3.0,
        lookback_period=15,
        entry_threshold=2.2,
        exit_threshold=0.4,
        min_correlation=0.65
    )


@pytest.fixture
def backtest_engine(backtest_config):
    """Create backtest engine with default config"""
    from src.backtesting.engine import BacktestEngine
    return BacktestEngine(backtest_config)


@pytest.fixture
def minimal_backtest_config():
    """Minimal backtest config for edge case testing"""
    from src.backtesting.engine import BacktestConfig
    return BacktestConfig(
        initial_capital=100,
        position_size_pct=0.01,
        max_positions=1,
        lookback_period=5,
        entry_threshold=1.0,
        exit_threshold=0.1,
        min_correlation=0.0
    )


# ============================================================================
# Trade Fixtures
# ============================================================================

@pytest.fixture
def sample_trade():
    """Create a sample winning trade"""
    from src.backtesting.engine import Trade
    
    entry_time = datetime(2025, 1, 1, 10, 0, 0)
    exit_time = datetime(2025, 1, 1, 12, 0, 0)
    
    return Trade(
        entry_time=entry_time,
        entry_price_eurusd=1.0800,
        entry_price_gbpusd=1.2700,
        entry_zscore=-2.5,
        entry_correlation=0.75,
        exit_time=exit_time,
        exit_price_eurusd=1.0820,
        exit_price_gbpusd=1.2680,
        exit_zscore=-0.2,
        exit_reason="Take profit",
        direction=1,
        pnl_total=10.0,  # Positive P&L
        transaction_cost=1.0,  # 1 pip spread (FXCM Standard)
        slippage_cost=0.3,     # Minimal slippage
        holding_period_hours=2
    )


@pytest.fixture
def sample_losing_trade():
    """Create a sample losing trade"""
    from src.backtesting.engine import Trade
    
    entry_time = datetime(2025, 1, 1, 10, 0, 0)
    exit_time = datetime(2025, 1, 1, 11, 0, 0)
    
    return Trade(
        entry_time=entry_time,
        entry_price_eurusd=1.0800,
        entry_price_gbpusd=1.2700,
        entry_zscore=2.5,
        entry_correlation=0.75,
        exit_time=exit_time,
        exit_price_eurusd=1.0780,
        exit_price_gbpusd=1.2720,
        exit_zscore=3.2,
        exit_reason="Stop loss",
        direction=-1,
        transaction_cost=1.0,  # 1 pip spread (FXCM Standard)
        slippage_cost=0.3      # Minimal slippage
    )


@pytest.fixture
def sample_trades_list(sample_trade, sample_losing_trade):
    """Create a list of sample trades"""
    return [sample_trade, sample_losing_trade]


# ============================================================================
# Utility Functions
# ============================================================================

def create_market_data(eurusd_prices: List[float], gbpusd_prices: List[float]) -> Dict:
    """Helper to create market data dict from price lists"""
    timestamps = pd.date_range(start='2025-01-01', periods=len(eurusd_prices), freq='H')
    
    eurusd = pd.DataFrame({
        'open': eurusd_prices,
        'high': [p * 1.0002 for p in eurusd_prices],
        'low': [p * 0.9998 for p in eurusd_prices],
        'close': eurusd_prices,
        'volume': [5000] * len(eurusd_prices)
    }, index=timestamps)
    
    gbpusd = pd.DataFrame({
        'open': gbpusd_prices,
        'high': [p * 1.0003 for p in gbpusd_prices],
        'low': [p * 0.9997 for p in gbpusd_prices],
        'close': gbpusd_prices,
        'volume': [4000] * len(gbpusd_prices)
    }, index=timestamps)
    
    return {
        'EUR/USD': eurusd,
        'GBP/USD': gbpusd
    }


def create_ohlcv(prices: List[float], volumes: List[int] = None) -> pd.DataFrame:
    """Helper to create OHLCV DataFrame from price list"""
    if volumes is None:
        volumes = [5000] * len(prices)
    
    timestamps = pd.date_range(start='2025-01-01', periods=len(prices), freq='H')
    
    return pd.DataFrame({
        'open': prices,
        'high': [p * 1.0002 for p in prices],
        'low': [p * 0.9998 for p in prices],
        'close': prices,
        'volume': volumes
    }, index=timestamps)

# API Documentation

Complete API reference for the Statistical Arbitrage Trading System.

## Table of Contents

- [Strategy Module](#strategy-module)
- [Backtesting Module](#backtesting-module)
- [Paper Trading Module](#paper-trading-module)
- [Risk Management](#risk-management)
- [Data Handling](#data-handling)
- [Utilities](#utilities)

---

## Strategy Module

### StatisticalArbitrageStrategy

Core strategy implementation for pairs trading.

#### Class Definition

```python
class StatisticalArbitrageStrategy:
    """
    Statistical arbitrage strategy for correlated pairs.
    
    Parameters
    ----------
    lookback : int, default=15
        Rolling window for z-score calculation (hours)
    entry_threshold : float, default=2.2
        Z-score threshold for entry
    exit_threshold : float, default=0.4
        Z-score threshold for exit
    stop_loss : float, default=3.0
        Z-score threshold for stop loss
    min_correlation : float, default=0.65
        Minimum correlation to trade
    """
```

#### Methods

##### `__init__(params: Dict)`

Initialize strategy with parameters.

```python
params = {
    'lookback': 15,
    'entry': 2.2,
    'exit': 0.4,
    'stop_loss': 3.0,
    'min_corr': 0.65
}
strategy = StatisticalArbitrageStrategy(params)
```

##### `calculate_spread(eurusd: Series, gbpusd: Series) -> Tuple[Series, Series]`

Calculate spread and correlation between pairs.

**Parameters:**
- `eurusd`: EUR/USD price series
- `gbpusd`: GBP/USD price series

**Returns:**
- Tuple of (z_score, correlation)

```python
z_score, correlation = strategy.calculate_spread(eurusd_prices, gbpusd_prices)
```

##### `generate_signal(z_score: float, correlation: float) -> Signal`

Generate trading signal based on z-score and correlation.

**Parameters:**
- `z_score`: Current z-score
- `correlation`: Current correlation

**Returns:**
- `Signal` enum: BUY_SPREAD, SELL_SPREAD, or HOLD

```python
signal = strategy.generate_signal(-2.5, 0.75)
# Returns: Signal.BUY_SPREAD
```

##### `check_exit(position: Position, z_score: float) -> ExitSignal`

Check if position should be exited.

**Parameters:**
- `position`: Current position (LONG_SPREAD or SHORT_SPREAD)
- `z_score`: Current z-score

**Returns:**
- `ExitSignal`: EXIT, STOP_LOSS, or HOLD

```python
exit_signal = strategy.check_exit(Position.LONG_SPREAD, -0.3)
# Returns: ExitSignal.EXIT
```

#### Enums

```python
class Signal(Enum):
    HOLD = 0
    BUY_SPREAD = 1
    SELL_SPREAD = 2

class Position(Enum):
    FLAT = 0
    LONG_SPREAD = 1
    SHORT_SPREAD = 2

class ExitSignal(Enum):
    HOLD = 0
    EXIT = 1
    STOP_LOSS = 2
```

---

## Backtesting Module

### BacktestEngine

Historical backtesting engine.

#### Class Definition

```python
class BacktestEngine:
    """
    Backtesting engine for strategy validation.
    
    Parameters
    ----------
    strategy : StatisticalArbitrageStrategy
        Strategy instance
    initial_capital : float, default=10000
        Starting capital
    commission : float, default=0.0001
        Commission rate per trade
    slippage : float, default=0.00005
        Slippage per trade
    """
```

#### Methods

##### `run(data: Dict[str, DataFrame]) -> BacktestResult`

Run backtest on historical data.

**Parameters:**
- `data`: Dictionary with 'eurusd' and 'gbpusd' DataFrames

**Returns:**
- `BacktestResult` object

```python
engine = BacktestEngine(strategy, initial_capital=10000)
result = engine.run({
    'eurusd': eurusd_data,
    'gbpusd': gbpusd_data
})

print(result.metrics)
print(result.trades)
```

#### BacktestResult

```python
@dataclass
class BacktestResult:
    """Backtest results container."""
    
    # Performance Metrics
    total_return: float
    annual_return: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    
    # Trade Statistics
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    profit_factor: float
    
    # Detailed Data
    trades: DataFrame
    equity_curve: DataFrame
    positions: DataFrame
```

---

### WalkForwardAnalysis

Walk-forward optimization and validation.

#### Class Definition

```python
class WalkForwardAnalysis:
    """
    Walk-forward analysis for parameter validation.
    
    Parameters
    ----------
    strategy_class : class
        Strategy class to test
    param_grid : Dict
        Parameter search space
    train_size : int, default=2000
        Training window size (bars)
    test_size : int, default=500
        Test window size (bars)
    """
```

#### Methods

##### `run(data: Dict[str, DataFrame]) -> WalkForwardResult`

Run walk-forward analysis.

```python
analyzer = WalkForwardAnalysis(
    strategy_class=StatisticalArbitrageStrategy,
    param_grid={
        'lookback': [10, 15, 20],
        'entry': [2.0, 2.2, 2.5],
        'exit': [0.3, 0.4, 0.5]
    }
)

result = analyzer.run(data)
print(result.best_params)
print(result.oos_performance)
```

---

## Paper Trading Module

### PaperTradingEngine

Simulated live trading engine.

#### Class Definition

```python
class PaperTradingEngine:
    """
    Paper trading engine for simulated live trading.
    
    Parameters
    ----------
    strategy : StatisticalArbitrageStrategy
        Strategy instance
    initial_capital : float, default=10000
        Starting capital
    speed : float, default=1.0
        Simulation speed multiplier
    """
```

#### Methods

##### `run(data: Dict[str, DataFrame], num_bars: int = None) -> PaperTradingResult`

Run paper trading simulation.

**Parameters:**
- `data`: Dictionary with price DataFrames
- `num_bars`: Number of bars to simulate (None = all)

**Returns:**
- `PaperTradingResult` object

```python
engine = PaperTradingEngine(strategy, initial_capital=10000)
result = engine.run(data, num_bars=5000)

print(result.final_capital)
print(result.trades)
```

##### `start_live_mode(callback: Callable) -> None`

Start in live mode with real-time callback.

```python
def on_bar(bar_data):
    # Process new bar
    signal = strategy.generate_signal(...)
    if signal != Signal.HOLD:
        execute_trade(signal)

engine.start_live_mode(on_bar)
```

---

### DataStream

Historical data stream simulator.

#### Class Definition

```python
class DataStream:
    """
    Simulates real-time data stream from historical data.
    
    Parameters
    ----------
    eurusd_data : DataFrame
        EUR/USD historical data
    gbpusd_data : DataFrame
        GBP/USD historical data
    speed : float, default=1.0
        Simulation speed (1.0 = real-time)
    """
```

#### Methods

##### `__iter__() -> Iterator`

Returns iterator for bar-by-bar iteration.

```python
stream = DataStream(eurusd_data, gbpusd_data, speed=10.0)

for timestamp, bar in stream:
    # Process bar
    print(f"{timestamp}: EUR/USD={bar['eurusd_close']}")
```

##### `get_current_bar() -> Dict`

Get current bar data.

```python
bar = stream.get_current_bar()
# Returns: {'eurusd_close': 1.0750, 'gbpusd_close': 1.2650, ...}
```

##### `advance() -> bool`

Advance to next bar. Returns False if end of data.

```python
while stream.advance():
    bar = stream.get_current_bar()
    # Process bar
```

---

### PerformanceTracker

Tracks and records paper trading performance.

#### Class Definition

```python
class PerformanceTracker:
    """
    Tracks paper trading performance metrics.
    
    Parameters
    ----------
    initial_capital : float
        Starting capital
    output_dir : str, default='paper_trading_results'
        Directory for results
    """
```

#### Methods

##### `record_trade(trade: Trade) -> None`

Record a completed trade.

```python
tracker.record_trade(Trade(
    id='abc123',
    entry_time=datetime.now(),
    exit_time=datetime.now(),
    direction='BUY_SPREAD',
    entry_z=-2.5,
    exit_z=-0.3,
    pnl=1.50,
    net_pnl=1.23
))
```

##### `record_equity(capital: float, timestamp: datetime) -> None`

Record equity at point in time.

```python
tracker.record_equity(10500.00, datetime.now())
```

##### `generate_report() -> Dict`

Generate performance report.

```python
report = tracker.generate_report()
print(report['win_rate'])  # 0.544
print(report['profit_factor'])  # 2.27
```

##### `save_session() -> None`

Save session data to file.

```python
tracker.save_session()
# Saves to: paper_trading_results/session_YYYYMMDD_HHMMSS/
```

---

## Risk Management

### RiskManager

Position sizing and risk controls.

#### Class Definition

```python
class RiskManager:
    """
    Risk management for position sizing and limits.
    
    Parameters
    ----------
    max_position_size : float, default=0.10
        Maximum position as fraction of capital
    max_daily_loss : float, default=0.03
        Maximum daily loss as fraction of capital
    max_drawdown : float, default=0.10
        Maximum drawdown as fraction of capital
    """
```

#### Methods

##### `calculate_position_size(capital: float, signal: Signal) -> float`

Calculate position size based on risk parameters.

```python
position_size = risk_manager.calculate_position_size(10000, Signal.BUY_SPREAD)
# Returns: 1000 (10% of capital)
```

##### `can_trade(capital: float, daily_pnl: float, drawdown: float) -> bool`

Check if trading is allowed given risk limits.

```python
if risk_manager.can_trade(10000, -200, 0.05):
    # Trade allowed
    pass
else:
    # Risk limit exceeded
    pass
```

##### `update_daily_pnl(pnl: float) -> None`

Update daily P&L tracking.

```python
risk_manager.update_daily_pnl(50.00)
```

##### `reset_daily_stats() -> None`

Reset daily statistics (call at day start).

```python
risk_manager.reset_daily_stats()
```

---

## Data Handling

### DataLoader

Loads and validates historical data.

#### Class Definition

```python
class DataLoader:
    """
    Loads OHLCV data from CSV files.
    
    Parameters
    ----------
    data_dir : str, default='data'
        Root data directory
    """
```

#### Methods

##### `load_pair(pair: str, timeframe: str = 'H1') -> DataFrame`

Load data for a currency pair.

**Parameters:**
- `pair`: Pair name (e.g., 'EURUSD')
- `timeframe`: Timeframe (e.g., 'H1')

**Returns:**
- DataFrame with OHLCV data

```python
loader = DataLoader(data_dir='data')
eurusd = loader.load_pair('EURUSD', timeframe='H1')
# Returns: DataFrame with columns: DateTime, Open, High, Low, Close, Volume
```

##### `load_multiple(pairs: List[str], timeframe: str = 'H1') -> Dict[str, DataFrame]`

Load multiple pairs.

```python
data = loader.load_multiple(['EURUSD', 'GBPUSD'], timeframe='H1')
# Returns: {'EURUSD': df1, 'GBPUSD': df2}
```

##### `validate_data(data: DataFrame) -> bool`

Validate data quality.

```python
is_valid = loader.validate_data(eurusd)
if not is_valid:
    print("Data has issues: gaps, NaNs, etc.")
```

---

### DataProcessor

Data preprocessing and transformation.

#### Class Definition

```python
class DataProcessor:
    """Data preprocessing utilities."""
```

#### Methods

##### `calculate_returns(prices: Series) -> Series`

Calculate percentage returns.

```python
returns = DataProcessor.calculate_returns(prices)
```

##### `calculate_z_score(spread: Series, lookback: int) -> Series`

Calculate rolling z-score.

```python
z_score = DataProcessor.calculate_z_score(spread, lookback=15)
```

##### `align_data(pair1: DataFrame, pair2: DataFrame) -> Tuple[DataFrame, DataFrame]`

Align two DataFrames by timestamp.

```python
eurusd_aligned, gbpusd_aligned = DataProcessor.align_data(eurusd, gbpusd)
```

##### `remove_outliers(data: DataFrame, n_std: float = 5.0) -> DataFrame`

Remove outlier bars.

```python
clean_data = DataProcessor.remove_outliers(data, n_std=5.0)
```

---

## Utilities

### Logger

Centralized logging.

```python
from src.utils.logger import setup_logger

logger = setup_logger(name='strategy', level='INFO')
logger.info("Strategy initialized")
logger.warning("Low correlation detected")
logger.error("Trade execution failed")
```

### Config

Configuration management.

```python
from src.utils.config import Config

config = Config('config/settings.yaml')
lookback = config.get('strategy.lookback', default=15)
```

### Metrics

Performance metrics calculation.

```python
from src.utils.metrics import calculate_sharpe, calculate_drawdown

sharpe = calculate_sharpe(returns, risk_free_rate=0.02)
drawdown = calculate_drawdown(equity_curve)
```

---

## Complete Example

### Backtest Example

```python
from src.strategy.statistical_arb import StatisticalArbitrageStrategy
from src.backtesting.engine import BacktestEngine
from src.data.loader import DataLoader

# 1. Load data
loader = DataLoader()
data = loader.load_multiple(['EURUSD', 'GBPUSD'])

# 2. Create strategy
params = {
    'lookback': 15,
    'entry': 2.2,
    'exit': 0.4,
    'stop_loss': 3.0,
    'min_corr': 0.65
}
strategy = StatisticalArbitrageStrategy(params)

# 3. Run backtest
engine = BacktestEngine(strategy, initial_capital=10000)
result = engine.run(data)

# 4. Print results
print(f"Total Return: {result.total_return:.2%}")
print(f"Win Rate: {result.win_rate:.1%}")
print(f"Profit Factor: {result.profit_factor:.2f}")
```

### Paper Trading Example

```python
from src.strategy.statistical_arb import StatisticalArbitrageStrategy
from src.paper_trading.engine import PaperTradingEngine
from src.data.loader import DataLoader

# 1. Load data
loader = DataLoader()
data = loader.load_multiple(['EURUSD', 'GBPUSD'])

# 2. Create strategy
strategy = StatisticalArbitrageStrategy(params)

# 3. Run paper trading
engine = PaperTradingEngine(strategy, initial_capital=10000, speed=10.0)
result = engine.run(data, num_bars=5000)

# 4. Generate report
print(f"Final Capital: ${result.final_capital:.2f}")
print(f"Total Trades: {len(result.trades)}")
```

---

## Type Hints

Common type hints used throughout:

```python
from typing import Dict, List, Tuple, Optional, Union, Callable
from pandas import DataFrame, Series
from datetime import datetime
from enum import Enum

# Price data
PriceData = Dict[str, DataFrame]

# Trade record
Trade = Dict[str, Union[str, datetime, float]]

# Signal types
SignalType = Union['HOLD', 'BUY_SPREAD', 'SELL_SPREAD']

# Callback function
Callback = Callable[[Dict], None]
```

---

## Error Handling

Common exceptions:

```python
class StrategyError(Exception):
    """Strategy-related errors."""
    
class DataError(Exception):
    """Data loading/processing errors."""
    
class RiskLimitError(Exception):
    """Risk limit exceeded."""
    
class OrderError(Exception):
    """Order execution errors."""
```

---

## Versioning

Current version: **1.0.0**

See `CHANGELOG.md` for version history.

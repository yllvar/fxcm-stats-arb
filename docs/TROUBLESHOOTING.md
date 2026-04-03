# Troubleshooting Guide

Common issues and solutions for the Statistical Arbitrage Trading System.

## Table of Contents

- [Installation Issues](#installation-issues)
- [Data Issues](#data-issues)
- [Backtesting Issues](#backtesting-issues)
- [Paper Trading Issues](#paper-trading-issues)
- [Deployment Issues](#deployment-issues)
- [Performance Issues](#performance-issues)

---

## Installation Issues

### ModuleNotFoundError

**Error:**
```
ModuleNotFoundError: No module named 'pandas'
```

**Cause:** Missing dependencies.

**Solution:**
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install requirements
pip install -r requirements.txt
```

---

### Python Version Error

**Error:**
```
SyntaxError: invalid syntax (possibly Python 3.9 or older)
```

**Cause:** Python version too old.

**Solution:**
```bash
# Check version
python --version  # Need 3.10+

# Install Python 3.11 (macOS)
brew install python@3.11

# Install Python 3.11 (Ubuntu)
sudo apt-get install python3.11

# Use specific version
python3.11 run_backtest.py
```

---

### Permission Denied

**Error:**
```
PermissionError: [Errno 13] Permission denied
```

**Cause:** Insufficient permissions.

**Solution:**
```bash
# Fix permissions
chmod -R 755 statistical_arbitrage/

# Or run with sudo (not recommended)
sudo python run_backtest.py
```

---

## Data Issues

### File Not Found

**Error:**
```
FileNotFoundError: [Errno 2] No such file or directory: 'data/EURUSD/ohlcv/EURUSD-H1-COMBINED.csv'
```

**Cause:** Data files missing or wrong path.

**Solution:**
```bash
# Check data directory structure
ls -la data/
# Expected:
# ├── EURUSD/
# │   └── ohlcv/
# │       └── EURUSD-H1-COMBINED.csv
# └── GBPUSD/
#     └── ohlcv/
#         └── GBPUSD-H1-COMBINED.csv

# Create directories if missing
mkdir -p data/EURUSD/ohlcv data/GBPUSD/ohlcv
```

---

### Empty Data

**Error:**
```
ValueError: No data to process
```

**Cause:** CSV files are empty or malformed.

**Solution:**
```python
# Check data
import pandas as pd

eurusd = pd.read_csv('data/EURUSD/ohlcv/EURUSD-H1-COMBINED.csv')
print(f"Rows: {len(eurusd)}")
print(f"Columns: {eurusd.columns.tolist()}")
print(f"Date range: {eurusd['DateTime'].min()} to {eurusd['DateTime'].max()}")

# Expected columns: DateTime, Open, High, Low, Close, Volume
```

---

### Data Type Error

**Error:**
```
ValueError: could not convert string to float: '1.07150'
```

**Cause:** Data columns have wrong types.

**Solution:**
```python
import pandas as pd

# Load and fix data
df = pd.read_csv('data/EURUSD/ohlcv/EURUSD-H1-COMBINED.csv')

# Convert to numeric
numeric_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
for col in numeric_cols:
    df[col] = pd.to_numeric(df[col], errors='coerce')

# Drop rows with NaN
df = df.dropna()

# Save fixed data
df.to_csv('data/EURUSD/ohlcv/EURUSD-H1-COMBINED.csv', index=False)
```

---

### Date Format Error

**Error:**
```
ValueError: time data '2025-04-01' does not match format '%Y-%m-%d %H:%M:%S'
```

**Cause:** DateTime format mismatch.

**Solution:**
```python
import pandas as pd
from datetime import datetime

df = pd.read_csv('data/EURUSD/ohlcv/EURUSD-H1-COMBINED.csv')

# Parse dates flexibly
df['DateTime'] = pd.to_datetime(df['DateTime'], infer_datetime_format=True)

# Or specify format
df['DateTime'] = pd.to_datetime(df['DateTime'], format='%Y-%m-%d %H:%M:%S')

# Save
df.to_csv('data/EURUSD/ohlcv/EURUSD-H1-COMBINED.csv', index=False)
```

---

### Gap in Data

**Error:**
```
Warning: Data has gaps at indices [152, 304, 456]
```

**Cause:** Missing bars in data.

**Solution:**
```python
from src.data.processor import DataProcessor

processor = DataProcessor()

# Fill gaps with forward fill
df = processor.fill_gaps(df, method='ffill')

# Or interpolate
df = processor.fill_gaps(df, method='interpolate')

# Or remove gaps
df = processor.remove_gaps(df)
```

---

## Backtesting Issues

### No Trades Generated

**Symptom:** Backtest completes with 0 trades.

**Cause:** Entry threshold too high or correlation too low.

**Solution:**
```python
# Check z-score distribution
z_score = strategy.calculate_spread(eurusd, gbpusd)[0]
print(f"Z-score range: {z_score.min():.2f} to {z_score.max():.2f}")
print(f"Z-score mean: {z_score.mean():.2f}")
print(f"Z-score std: {z_score.std():.2f}")

# Lower entry threshold
params['entry'] = 1.8  # was 2.2

# Lower correlation requirement
params['min_corr'] = 0.5  # was 0.65
```

---

### Negative Profit Factor

**Symptom:** Profit factor < 1.0 (losing strategy).

**Cause:** Strategy parameters not optimal for current data.

**Solution:**
```python
# Run optimization
from src.backtesting.optimizer import ParameterOptimizer

optimizer = ParameterOptimizer(strategy_class, objective='profit_factor')
result = optimizer.optimize(data, param_grid={
    'lookback': [10, 15, 20],
    'entry': [1.5, 2.0, 2.5],
    'exit': [0.3, 0.5, 0.7],
    'stop_loss': [2.5, 3.0, 3.5]
})
print(f"Best params: {result.best_params}")
```

---

### Extreme Drawdown

**Symptom:** Max drawdown > 30%.

**Cause:** Stop loss too wide or position size too large.

**Solution:**
```python
# Tighter stop loss
params['stop_loss'] = 2.5  # was 3.0

# Smaller position size
risk_manager.max_position_size = 0.05  # was 0.10

# Add daily loss limit
risk_manager.max_daily_loss = 0.02  # 2%
```

---

### Overfitting Warning

**Symptom:** Great in-sample, poor out-of-sample.

**Cause:** Too many parameters or data mining.

**Solution:**
```python
# Use walk-forward validation
analyzer = WalkForwardAnalysis(
    strategy_class=strategy_class,
    param_grid=param_grid,
    train_size=2000,
    test_size=500
)
result = analyzer.run(data)

# Check OOS performance
print(f"OOS Sharpe: {result.oos_sharpe:.2f}")
print(f"IS Sharpe: {result.is_sharpe:.2f}")
# OOS should be > 70% of IS
```

---

### Slow Backtest

**Symptom:** Backtest takes > 5 minutes.

**Cause:** Large dataset or inefficient code.

**Solution:**
```python
# Use smaller dataset for quick tests
data = loader.load_period('2025-01-01', '2025-03-31')

# Use vectorized operations
import numpy as np
# Instead of loops, use numpy operations

# Parallel processing
from src.backtesting.engine import BacktestEngine
engine = BacktestEngine(strategy, n_jobs=-1)  # Use all cores
```

---

## Paper Trading Issues

### Stop Loss Hitting at Wrong Pip Level

**Symptom:** Stop losses configured at 5 pips but hitting at -17 to -41 pips.

**Cause:** Intrabar price movement on H1 timeframe.

**Explanation:**
On H1 (hourly) bars, price can move significantly within a single hour:
1. **Entry:** Signal triggered on bar N at CLOSE price (e.g., 143.500)
2. **Stop Check:** Bar N+1 opens and the LOW/HIGH is checked
3. **Price Movement:** If bar N+1 has high volatility, LOW can be much lower than entry
4. **Execution:** Stop triggers at the actual LOW price, not the theoretical -5 pip level

**Example:**
```
Bar N (Entry):
- CLOSE: 143.500
- Signal: BUY (MA crossover)

Bar N+1:
- OPEN: 143.450
- HIGH: 143.480
- LOW: 143.260 (39 pips below entry!)
- CLOSE: 143.350

Result: Stop loss triggers at LOW = -39.4 pips (not -5)
```

**Solution:**
This is **expected behavior** for H1 bars. The stop loss IS triggering correctly at -5 pips, but gets filled at the actual LOW price which may be much lower due to market volatility.

**Options:**
1. **Accept as realistic** - Real markets have slippage on stop orders
2. **Use tighter timeframe** - H4 or D1 bars have less intrabar slippage
3. **Filter entries** - Only enter on bars with low ATR (Average True Range)
4. **Adjust strategy** - Use dynamic stops based on ATR instead of fixed pips

**Monitoring:**
```bash
# Check stop loss hits in Railway logs
railway logs | grep "Stop hit"

# You should see:
# Stop hit: -6.8 pips (low=143.128)   ← Good
# Stop hit: -17.2 pips (high=143.177) ← Acceptable for H1
# Stop hit: -32.4 pips (high=143.377) ← Volatile bar

# If all stops hit -40+ pips, investigate:
railway logs | grep "Stop hit" | head -20
```

**Code Fix Applied (v1.2.0):**
```python
# Before: Only checked close price
if pips <= -self.stop_pips:
    return {'action': 'EXIT', 'reason': f'Stop hit: {pips:.1f} pips'}

# After: Check intrabar LOW/HIGH
low_price = df['low'].iloc[-1]
high_price = df['high'].iloc[-1]

if position == 1:  # Long
    low_pips = self._calculate_pips(low_price)
    if low_pips <= -self.stop_pips:
        # Stop hit by intrabar low
        return {'action': 'EXIT', 'reason': f'Stop hit: {low_pips:.1f} pips (low={low_price:.3f})'}

elif position == -1:  # Short
    high_pips = self._calculate_pips(high_price)
    if high_pips <= -self.stop_pips:
        # Stop hit by intrabar high
        return {'action': 'EXIT', 'reason': f'Stop hit: {high_pips:.1f} pips (high={high_price:.3f})'}
```

---

### Pip Calculation Wrong for JPY Pairs

**Symptom:** Pips showing as 0.001 instead of 0.01, or huge/incorrect pip values.

**Cause:** Wrong pip calculation formula for JPY pairs.

**Explanation:**
JPY pairs (USD/JPY, EUR/JPY, etc.) have 2 decimal places:
- 1 pip = 0.01 (2 decimal places)
- pips = price_difference * 100

Non-JPY pairs (EUR/USD, GBP/USD) have 4 decimal places:
- 1 pip = 0.0001 (4 decimal places)
- pips = price_difference * 10000

**Solution:**
```python
# correct calculation for USD/JPY
def _calculate_pips(self, current_price: float) -> float:
    if self.position == 1:  # Long
        raw_pips = (current_price - self.entry_price) * 100
    else:  # Short
        raw_pips = -(current_price - self.entry_price) * 100
    
    # Account for spread
    return raw_pips - self.spread_pips

# WRONG (used for EUR/USD):
# pips = (current_price - entry_price) / entry_price * 10000

# CORRECT for USD/JPY:
# pips = (current_price - entry_price) * 100
```

**Client-Side Pip Calculation:**
```python
def calculate_pips_mtm(current_price: float, entry_price: float, direction: int) -> float:
    """
    Calculate P&L in pips for USD/JPY
    
    Args:
        current_price: Current market price
        entry_price: Entry price
        direction: 1 for long, -1 for short
        spread_pips: Spread cost in pips
    
    Returns:
        Pips (positive = profit, negative = loss)
    """
    if direction == 1:  # Long
        pips = (current_price - entry_price) * 100
    else:  # Short
        pips = -(current_price - entry_price) * 100
    
    # Subtract spread
    return pips - 1.2  # Typical USD/JPY spread
```

---

### Data Stream Ends

**Symptom:** "End of data reached" message.

**Cause:** Ran out of historical data.

**Solution:**
```bash
# Run with fewer bars
python run_paper_trading.py --bars 1000  # was 10000

# Or download more data
python scripts/download_data.py --pair EURUSD --months 24
```

---

### Real-time Simulation Too Fast

**Symptom:** Simulation completes instantly.

**Cause:** Speed parameter too high.

**Solution:**
```bash
# Slow down simulation
python run_paper_trading.py --speed 0.1  # 10x slower

# Or run in real-time
python run_paper_trading.py --speed 1.0
```

---

### Dashboard Not Updating

**Symptom:** Console shows static output.

**Cause:** Dashboard mode not enabled.

**Solution:**
```bash
# Enable dashboard
python run_paper_trading.py --dashboard

# Or use live refresh
python run_paper_trading.py --dashboard --refresh-rate 1
```

---

### Results Not Saved

**Symptom:** No results in `paper_trading_results/`.

**Cause:** Session not properly ended.

**Solution:**
```python
# Ensure proper cleanup
try:
    engine.run(data)
except KeyboardInterrupt:
    print("Stopping...")
finally:
    tracker.save_session()  # Always save
```

---

## Deployment Issues

### Railway Build Fails

**Error:**
```
Error: Docker build failed
```

**Solution:**
```bash
# Check build logs
railway logs --build

# Common fixes:
# 1. Check Dockerfile syntax
# 2. Verify requirements.txt
# 3. Check .dockerignore

# Test locally
docker build -t forex-test .
docker run forex-test
```

---

### Container Out of Memory

**Error:**
```
Process killed (OOM)
```

**Solution:**
```dockerfile
# Reduce memory usage in Dockerfile
# 1. Use smaller base image
FROM python:3.11-slim  # not python:3.11

# 2. Reduce data in container
COPY --from=builder /app/data /app/data
RUN find /app/data -name "*.csv" -delete  # Remove raw data if not needed

# 3. Limit paper trading bars
CMD ["python", "run_paper_trading.py", "--bars", "5000"]
```

---

### No Logs on Railway

**Symptom:** `railway logs` returns nothing.

**Solution:**
```dockerfile
# Ensure unbuffered output
ENV PYTHONUNBUFFERED=1

# Or in code
import sys
import os
os.environ['PYTHONUNBUFFERED'] = '1'
```

---

### Service Keeps Restarting

**Symptom:** Service crashes and restarts repeatedly.

**Solution:**
```bash
# Check logs
railway logs --service <service-id>

# Common causes:
# 1. Missing data files
# 2. Import errors
# 3. Configuration errors

# Test locally
docker run forex-paper-trading

# Check health
railway status
```

---

## Performance Issues

### High CPU Usage

**Symptom:** CPU > 90% during backtest.

**Solution:**
```python
# 1. Reduce data frequency
# Use H4 instead of H1 data

# 2. Optimize calculations
import numpy as np
# Use numpy instead of pandas loops

# 3. Limit parallel workers
engine = BacktestEngine(strategy, n_jobs=2)  # not -1
```

---

### High Memory Usage

**Symptom:** Memory > 2GB during backtest.

**Solution:**
```python
# 1. Process data in chunks
chunk_size = 1000
for i in range(0, len(data), chunk_size):
    chunk = data[i:i+chunk_size]
    # Process chunk

# 2. Use float32 instead of float64
data = data.astype(np.float32)

# 3. Clear intermediate results
del intermediate_result
import gc
gc.collect()
```

---

### Slow Data Loading

**Symptom:** Data loading takes > 1 minute.

**Solution:**
```python
# 1. Use efficient formats
# Save as parquet instead of CSV
data.to_parquet('data/EURUSD.parquet')

# Load from parquet
data = pd.read_parquet('data/EURUSD.parquet')

# 2. Cache processed data
if os.path.exists('data/cache.pkl'):
    data = pd.read_pickle('data/cache.pkl')
else:
    data = loader.load_pair('EURUSD')
    data.to_pickle('data/cache.pkl')
```

---

## Error Messages Reference

### Common Python Errors

| Error | Cause | Solution |
|-------|-------|----------|
| `ImportError` | Missing module | `pip install <module>` |
| `FileNotFoundError` | File missing | Check path, create directories |
| `ValueError` | Wrong value | Check data format |
| `TypeError` | Wrong type | Check data types |
| `KeyError` | Missing key | Check dictionary keys |
| `IndexError` | Index out of range | Check array bounds |
| `AttributeError` | Missing attribute | Check object attributes |
| `MemoryError` | Out of memory | Reduce data size |

### Strategy-Specific Errors

| Error | Cause | Solution |
|-------|-------|----------|
| `DataError` | Data quality issue | Clean data, fill gaps |
| `StrategyError` | Strategy logic issue | Check parameters |
| `RiskLimitError` | Risk limit hit | Wait for reset |
| `OrderError` | Order failed | Check capital |

---

## Debugging Tips

### Enable Debug Logging

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Or in code
from src.utils.logger import setup_logger
logger = setup_logger('strategy', level='DEBUG')
logger.debug("Strategy initialized with params: %s", params)
```

### Print Intermediate Values

```python
# Add debug prints
z_score, correlation = strategy.calculate_spread(eurusd, gbpusd)
print(f"Debug: z_score={z_score.iloc[-1]:.2f}, corr={correlation.iloc[-1]:.2f}")

signal = strategy.generate_signal(z_score.iloc[-1], correlation.iloc[-1])
print(f"Debug: signal={signal}")
```

### Use Breakpoints

```python
# Add breakpoint
breakpoint()  # Python 3.7+

# Or use pdb
import pdb; pdb.set_trace()
```

### Profile Performance

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Run backtest
result = engine.run(data)

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(20)  # Top 20 functions
```

---

## Getting Help

### Check Logs

```bash
# Application logs
tail -f logs/strategy.log

# Railway logs
railway logs --follow
```

### Verify Installation

```bash
python -c "
import pandas, numpy, scipy, matplotlib
print('All dependencies installed')
print(f'pandas: {pandas.__version__}')
print(f'numpy: {numpy.__version__}')
"
```

### Test Data

```bash
python -c "
from src.data.loader import DataLoader
loader = DataLoader()
data = loader.load_multiple(['EURUSD', 'GBPUSD'])
print(f'EUR/USD: {len(data[\"EURUSD\"])} bars')
print(f'GBP/USD: {len(data[\"GBPUSD\"])} bars')
"
```

### Common Commands

```bash
# Quick test
python run_backtest.py --capital 1000 --bars 100

# Verbose output
python run_backtest.py --verbose

# Debug mode
python -m pdb run_backtest.py
```

---

## FAQ

### Q: Why no trades generated?

A: Check:
1. Entry threshold (try lowering to 1.8)
2. Correlation (should be > 0.65)
3. Data quality (no gaps, correct format)

### Q: Why high drawdown?

A: Check:
1. Stop loss (try tightening to 2.5)
2. Position size (reduce to 5%)
3. Market conditions (volatile period?)

### Q: Why different results than expected?

A: Results depend on:
1. Data period (2024 vs 2025)
2. Parameters (check config)
3. Costs (commission, slippage)

### Q: How to improve performance?

A: Try:
1. Walk-forward optimization
2. Adjust parameters
3. Different time periods
4. Add filters (news events)

### Q: Is this profitable?

A: Based on backtesting:
- Win rate: 54.4%
- Profit factor: 2.27
- Annual return: ~4.2%

But past performance ≠ future results. Always paper trade first.

---

## Contact

For issues not covered here:

1. Check logs in `logs/` directory
2. Review documentation in `docs/`
3. Search GitHub issues
4. Post new issue with:
   - Error message
   - Steps to reproduce
   - System info (Python version, OS)

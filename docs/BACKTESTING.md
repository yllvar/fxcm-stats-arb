# Backtesting Guide

Complete guide to running and interpreting backtests for the Statistical Arbitrage Trading System.

## Overview

Backtesting validates strategy performance using historical data before risking real capital.

## Quick Start

### Run Standard Backtest

```bash
python run_backtest.py
```

### Run Full Analysis

```bash
python run_full_analysis.py
```

### Custom Parameters

```bash
python run_backtest.py --lookback 20 --entry 2.5 --exit 0.5 --capital 50000
```

## Backtest Configuration

### Command Line Options

| Option | Default | Description |
|--------|---------|-------------|
| `--lookback` | 15 | Rolling window (hours) |
| `--entry` | 2.2 | Entry z-score threshold |
| `--exit` | 0.4 | Exit z-score threshold |
| `--stop-loss` | 3.0 | Stop loss z-score |
| `--min-corr` | 0.65 | Minimum correlation |
| `--capital` | 10000 | Initial capital |
| `--commission` | 0.0001 | Commission rate |
| `--slippage` | 0.00005 | Slippage per trade |

### Configuration File

Create `config/backtest.yaml`:

```yaml
strategy:
  lookback: 15
  entry_threshold: 2.2
  exit_threshold: 0.4
  stop_loss: 3.0
  min_correlation: 0.65

capital:
  initial: 10000
  currency: USD

costs:
  commission: 0.0001
  slippage: 0.00005

output:
  dir: results
  save_trades: true
  save_charts: true
```

## Data Requirements

### Minimum Data

- **Period**: 6+ months (recommended: 1+ year)
- **Frequency**: H1 (hourly)
- **Pairs**: EUR/USD and GBP/USD
- **Quality**: No gaps, consistent timestamps

### Data Preparation

```python
from src.data.loader import DataLoader
from src.data.processor import DataProcessor

# Load data
loader = DataLoader()
data = loader.load_multiple(['EURUSD', 'GBPUSD'])

# Clean data
processor = DataProcessor()
data = processor.remove_outliers(data)
data = processor.fill_gaps(data)

# Align timestamps
eurusd, gbpusd = processor.align_data(data['EURUSD'], data['GBPUSD'])
```

## Running Backtests

### Basic Backtest

```python
from src.strategy.statistical_arb import StatisticalArbitrageStrategy
from src.backtesting.engine import BacktestEngine

# Create strategy
strategy = StatisticalArbitrageStrategy({
    'lookback': 15,
    'entry': 2.2,
    'exit': 0.4,
    'stop_loss': 3.0,
    'min_corr': 0.65
})

# Run backtest
engine = BacktestEngine(
    strategy=strategy,
    initial_capital=10000,
    commission=0.0001,
    slippage=0.00005
)

result = engine.run(data)
```

### Walk-Forward Analysis

```python
from src.backtesting.walk_forward import WalkForwardAnalysis

analyzer = WalkForwardAnalysis(
    strategy_class=StatisticalArbitrageStrategy,
    param_grid={
        'lookback': [10, 15, 20],
        'entry': [2.0, 2.2, 2.5],
        'exit': [0.3, 0.4, 0.5]
    },
    train_size=2000,
    test_size=500
)

result = analyzer.run(data)
print(f"Best parameters: {result.best_params}")
print(f"Out-of-sample Sharpe: {result.oos_sharpe:.2f}")
```

### Optimization

```python
from src.backtesting.optimizer import ParameterOptimizer

optimizer = ParameterOptimizer(
    strategy_class=StatisticalArbitrageStrategy,
    objective='sharpe_ratio',  # or 'profit_factor', 'win_rate'
    n_jobs=-1  # Use all CPU cores
)

result = optimizer.optimize(
    data=data,
    param_grid={
        'lookback': range(10, 31, 5),
        'entry': [1.8, 2.0, 2.2, 2.4, 2.6],
        'exit': [0.2, 0.4, 0.6, 0.8],
        'stop_loss': [2.5, 3.0, 3.5, 4.0]
    }
)

print(f"Best parameters: {result.best_params}")
print(f"Best Sharpe: {result.best_score:.2f}")
```

## Interpreting Results

### Performance Metrics

#### Return Metrics

| Metric | Description | Good Value |
|--------|-------------|------------|
| Total Return | Overall return | > 0% |
| Annual Return | Annualized return | > 4% |
| Monthly Return | Average monthly | > 0.3% |

#### Risk Metrics

| Metric | Description | Good Value |
|--------|-------------|------------|
| Sharpe Ratio | Risk-adjusted return | > 2.0 |
| Sortino Ratio | Downside risk-adjusted | > 2.5 |
| Max Drawdown | Largest peak-to-trough | < 15% |
| Calmar Ratio | Return / Max DD | > 1.0 |

#### Trade Metrics

| Metric | Description | Good Value |
|--------|-------------|------------|
| Win Rate | % of winning trades | > 50% |
| Profit Factor | Gross profit / Loss | > 1.5 |
| Avg Win | Average winning trade | - |
| Avg Loss | Average losing trade | - |
| Win/Loss Ratio | Avg Win / Avg Loss | > 1.5 |

### Example Output

```
═══════════════════════════════════════════════════════════
                 BACKTEST RESULTS SUMMARY
═══════════════════════════════════════════════════════════

PERFORMANCE METRICS
────────────────────────────────────────────────────────────
Total Return:              4.27%
Annual Return:             4.27%
Sharpe Ratio:              4.39
Sortino Ratio:             5.82
Max Drawdown:              8.21%
Calmar Ratio:              0.52

TRADE STATISTICS
────────────────────────────────────────────────────────────
Total Trades:              198
Winning Trades:            108
Losing Trades:             90
Win Rate:                  54.55%
Profit Factor:             2.27
Avg Win:                   $2.15
Avg Loss:                  -$1.45
Win/Loss Ratio:            1.48

COST ANALYSIS
────────────────────────────────────────────────────────────
Total Commission:          $4.75
Total Slippage:            $2.38
Total Costs:               $7.13
Cost Impact:               0.07%

═══════════════════════════════════════════════════════════
```

### Equity Curve Analysis

The equity curve shows capital over time:

```
Key Points to Check:

1. UPWARD TREND
   ✓ Consistent upward slope
   ✓ No extended flat periods

2. DRAWDOWNS
   ✓ Shallow drawdowns (< 15%)
   ✓ Quick recovery

3. CONSISTENCY
   ✓ Similar performance across periods
   ✓ No extreme outliers
```

### Monthly Returns Analysis

```
Month    Return    Trades    Win Rate
─────────────────────────────────────
Jan 25   +0.42%    18        55.6%
Feb 25   +0.31%    15        53.3%
Mar 25   +0.38%    17        58.8%
Apr 25   +0.29%    14        50.0%
May 25   +0.45%    19        57.9%
Jun 25   +0.33%    16        50.0%
```

**Check For:**
- Consistent positive months
- No extreme losses
- Reasonable trade frequency

### Trade Distribution Analysis

```
Profit Distribution:

$0-$1:     ████████░░░░░░░░  (45 trades)
$1-$2:     ████░░░░░░░░░░░░  (28 trades)
$2-$3:     ██░░░░░░░░░░░░░░  (15 trades)
$3+:       █░░░░░░░░░░░░░░░  (8 trades)

Loss Distribution:

$0-$1:     ████████░░░░░░░░  (42 trades)
$1-$2:     ███░░░░░░░░░░░░░  (22 trades)
$2-$3:     █░░░░░░░░░░░░░░░  (8 trades)
$3+:       ░░░░░░░░░░░░░░░░  (3 trades)
```

**Check For:**
- More winning trades than losing
- Wins slightly larger than losses
- Few large losses (stops working)

## Walk-Forward Analysis

### What is Walk-Forward?

```
┌─────────────────────────────────────────────────────────────┐
│                    Historical Data                          │
├─────────────┬─────────────┬─────────────┬─────────────────┤
│   Train 1   │   Test 1    │             │                 │
│             │             │             │                 │
├─────────────┼─────────────┼─────────────┼─────────────────┤
│             │   Train 2   │   Test 2    │                 │
│             │             │             │                 │
├─────────────┼─────────────┼─────────────┼─────────────────┤
│             │             │   Train 3   │     Test 3      │
│             │             │             │                 │
└─────────────┴─────────────┴─────────────┴─────────────────┘

Train: Optimize parameters
Test: Validate with out-of-sample data
```

### Walk-Forward Results

```
WALK-FORWARD ANALYSIS RESULTS
────────────────────────────────────────────────────────────

In-Sample Performance (Training)
  Sharpe Ratio:     5.23
  Win Rate:         58.2%
  Profit Factor:    2.89

Out-of-Sample Performance (Testing)
  Sharpe Ratio:     3.87
  Win Rate:         52.1%
  Profit Factor:    2.04

Best Parameters (Average across windows):
  lookback:         15.3
  entry:            2.21
  exit:             0.42
  stop_loss:        3.05

Parameter Stability:
  lookback:         ±2.1 (Low stability)
  entry:            ±0.15 (High stability)
  exit:             ±0.08 (High stability)
  stop_loss:        ±0.22 (Medium stability)
```

### Interpreting Walk-Forward

**Good Signs:**
- OOS Sharpe > 2.0
- OOS win rate > 50%
- OOS profit factor > 1.5
- Parameters stable (low variance)

**Warning Signs:**
- OOS much worse than IS (overfitting)
- Parameters vary wildly
- OOS Sharpe < 1.5

## Optimization

### Grid Search

```python
param_grid = {
    'lookback': [10, 15, 20, 25, 30],
    'entry': [1.8, 2.0, 2.2, 2.4, 2.6],
    'exit': [0.2, 0.4, 0.6, 0.8],
    'stop_loss': [2.5, 3.0, 3.5, 4.0]
}

# Total combinations: 5 × 5 × 4 × 4 = 400
```

### Optimization Results

```
Top 5 Parameter Sets:
─────────────────────────────────────────────────────────────
Rank  Sharpe  Params
─────────────────────────────────────────────────────────────
1     4.39    lookback=15, entry=2.2, exit=0.4, stop=3.0
2     4.21    lookback=20, entry=2.0, exit=0.4, stop=3.0
3     4.15    lookback=15, entry=2.4, exit=0.4, stop=3.5
4     4.08    lookback=10, entry=2.2, exit=0.4, stop=3.0
5     3.95    lookback=25, entry=2.2, exit=0.4, stop=3.0
```

### Avoiding Overfitting

1. **Use Walk-Forward**: Validate out-of-sample
2. **Parsimonious Models**: Prefer simpler parameters
3. **Cross-Validation**: Multiple test periods
4. **Parameter Stability**: Choose stable regions

## Output Files

### Directory Structure

```
results/
└── backtest_20260331_143022/
    ├── backtest_report.json      # Full metrics
    ├── trades.csv                # Trade log
    ├── equity_curve.csv          # Equity over time
    ├── parameters.json           # Parameters used
    └── charts/
        ├── equity_curve.png      # Equity chart
        ├── drawdown.png          # Drawdown chart
        ├── monthly_returns.png   # Monthly returns
        ├── z_score_distribution.png
        └── trade_pnl.png         # Trade P&L distribution
```

### Report JSON

```json
{
  "parameters": {
    "lookback": 15,
    "entry_threshold": 2.2,
    "exit_threshold": 0.4,
    "stop_loss": 3.0,
    "min_correlation": 0.65
  },
  "performance": {
    "total_return": 0.0427,
    "annual_return": 0.0427,
    "sharpe_ratio": 4.39,
    "sortino_ratio": 5.82,
    "max_drawdown": 0.0821,
    "calmar_ratio": 0.52
  },
  "trades": {
    "total": 198,
    "winning": 108,
    "losing": 90,
    "win_rate": 0.5455,
    "profit_factor": 2.27,
    "avg_win": 2.15,
    "avg_loss": -1.45
  },
  "costs": {
    "total_commission": 4.75,
    "total_slippage": 2.38,
    "total_costs": 7.13
  }
}
```

## Visualizations

### Equity Curve

```python
from src.backtesting.visualizer import Visualizer

viz = Visualizer()
viz.plot_equity_curve(result.equity_curve, save_path='charts/equity_curve.png')
```

### Drawdown Chart

```python
viz.plot_drawdown(result.equity_curve, save_path='charts/drawdown.png')
```

### Monthly Returns Heatmap

```python
viz.plot_monthly_returns(result.trades, save_path='charts/monthly_returns.png')
```

### Trade Distribution

```python
viz.plot_trade_distribution(result.trades, save_path='charts/trade_pnl.png')
```

## Common Issues

### Issue: No Trades Generated

**Causes:**
- Threshold too high
- Correlation too low
- Data quality issues

**Solutions:**
```python
# Lower thresholds
params['entry'] = 1.8
params['min_corr'] = 0.5

# Check data
print(f"Avg correlation: {data['eurusd'].corr(data['gbpusd']):.2f}")
```

### Issue: High Drawdown

**Causes:**
- Stop loss too wide
- Position size too large
- Correlation breakdown

**Solutions:**
```python
# Tighter stops
params['stop_loss'] = 2.5

# Smaller positions
risk_manager.max_position_size = 0.05
```

### Issue: Low Win Rate

**Causes:**
- Exit threshold too tight
- Market conditions changed

**Solutions:**
```python
# Wider exit
params['exit'] = 0.6

# Test different periods
```

### Issue: Overfitting

**Signs:**
- Great in-sample, poor out-of-sample
- Parameters change dramatically

**Solutions:**
- Use walk-forward analysis
- Simplify parameters
- Test on different time periods

## Best Practices

### 1. Start Simple

```python
# Start with default parameters
params = {
    'lookback': 15,
    'entry': 2.2,
    'exit': 0.4,
    'stop_loss': 3.0,
    'min_corr': 0.65
}
```

### 2. Validate Thoroughly

```python
# Always run walk-forward
analyzer = WalkForwardAnalysis(...)
result = analyzer.run(data)

# Check OOS performance
assert result.oos_sharpe > 2.0
assert result.oos_win_rate > 0.5
```

### 3. Document Everything

```python
# Save parameters
with open('results/parameters.json', 'w') as f:
    json.dump(params, f)

# Save results
result.save('results/backtest_001/')
```

### 4. Test Robustness

```python
# Test different periods
periods = [
    ('2024-01-01', '2024-06-30'),
    ('2024-07-01', '2024-12-31'),
    ('2025-01-01', '2025-06-30')
]

for start, end in periods:
    period_data = loader.load_period(start, end)
    result = engine.run(period_data)
    print(f"{start} to {end}: Sharpe = {result.sharpe_ratio:.2f}")
```

## Next Steps

After successful backtesting:

1. **Paper Trade**: Test in simulated live environment
2. **Monitor**: Track paper trading performance
3. **Compare**: Backtest vs paper trading
4. **Optimize**: Adjust if needed
5. **Deploy**: Go live when ready

## References

- "Evidence-Based Technical Analysis" by David Aronson
- "Quantitative Trading" by Ernest Chan
- "Algorithmic Trading" by Ernest Chan

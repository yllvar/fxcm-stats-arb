# Paper Trading Guide

Complete guide to running and monitoring paper trading simulations.

## Overview

Paper trading simulates live trading using historical data, allowing you to validate strategy performance without risking real capital.

## Quick Start

### Basic Paper Trading

```bash
python run_paper_trading.py
```

### With Custom Settings

```bash
python run_paper_trading.py --bars 5000 --speed 10 --capital 50000
```

### With Dashboard

```bash
python run_paper_trading.py --dashboard
```

## Command Line Options

| Option | Default | Description |
|--------|---------|-------------|
| `--bars` | 10000 | Number of bars to simulate |
| `--speed` | 1.0 | Simulation speed multiplier |
| `--capital` | 10000 | Initial capital |
| `--dashboard` | False | Enable live dashboard |
| `--no-dashboard` | True | Disable dashboard |
| `--output-dir` | paper_trading_results | Output directory |

## Configuration

### Command Line

```bash
# Run for 24 hours of trading (24 bars at H1)
python run_paper_trading.py --bars 24 --speed 1

# Quick test (500 bars at 10x speed)
python run_paper_trading.py --bars 500 --speed 10

# Extended simulation (10000 bars)
python run_paper_trading.py --bars 10000 --speed 5
```

### Configuration File

Create `config/paper_trading.yaml`:

```yaml
trading:
  initial_capital: 10000
  speed: 1.0
  num_bars: 10000
  dashboard: true

strategy:
  lookback: 15
  entry_threshold: 2.2
  exit_threshold: 0.4
  stop_loss: 3.0
  min_correlation: 0.65

output:
  dir: paper_trading_results
  save_interval: 100  # Save every 100 bars
```

## How It Works

### Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│                  Paper Trading Engine                        │
├─────────────────────────────────────────────────────────────┤
│  1. Load Historical Data                                     │
│     EUR/USD H1 + GBP/USD H1                                 │
│                     ↓                                        │
│  2. Initialize Strategy                                      │
│     Set parameters, create strategy instance                 │
│                     ↓                                        │
│  3. Simulate Real-Time                                       │
│     Feed bars one at a time (with speed multiplier)          │
│                     ↓                                        │
│  4. Generate Signals                                         │
│     Calculate z-score, check conditions                      │
│                     ↓                                        │
│  5. Execute Trades                                           │
│     Simulate order execution with costs                      │
│                     ↓                                        │
│  6. Track Performance                                        │
│     Record equity, trades, metrics                           │
│                     ↓                                        │
│  7. Save Results                                             │
│     Generate reports, save session data                      │
└─────────────────────────────────────────────────────────────┘
```

### Simulation Steps

```python
# 1. Load data
data = loader.load_multiple(['EURUSD', 'GBPUSD'])

# 2. Create data stream
stream = DataStream(
    eurusd_data=data['EURUSD'],
    gbpusd_data=data['GBPUSD'],
    speed=10.0  # 10x real-time
)

# 3. Initialize engine
engine = PaperTradingEngine(
    strategy=strategy,
    initial_capital=10000
)

# 4. Run simulation
for timestamp, bar in stream:
    # Get current prices
    eurusd_price = bar['eurusd_close']
    gbpusd_price = bar['gbpusd_close']
    
    # Generate signal
    signal = strategy.generate_signal(eurusd_price, gbpusd_price)
    
    # Execute if signal
    if signal != Signal.HOLD:
        engine.execute_trade(signal, timestamp)
    
    # Check exits
    engine.check_exits(z_score)
    
    # Update tracking
    tracker.record_equity(engine.capital, timestamp)
```

## Dashboard

### Enabling Dashboard

```bash
python run_paper_trading.py --dashboard
```

### Dashboard Output

```
═══════════════════════════════════════════════════════════
           PAPER TRADING DASHBOARD
═══════════════════════════════════════════════════════════

Session: 20260331_165851
Running for: 02:34:15

CAPITAL
────────────────────────────────────────────────────────────
Initial:    $10,000.00
Current:    $10,247.50
P&L:        +$247.50 (+2.48%)
Drawdown:   -$82.30 (-0.80%)

POSITION
────────────────────────────────────────────────────────────
Status:     FLAT
Last Trade: BUY_SPREAD @ Z=-2.45
Time:       2026-03-31 14:23:45

TRADE STATISTICS
────────────────────────────────────────────────────────────
Total Trades:      47
Winning Trades:    26
Losing Trades:     21
Win Rate:          55.3%
Profit Factor:     2.31
Avg Win:           $2.18
Avg Loss:          -$1.42

RECENT TRADES
────────────────────────────────────────────────────────────
14:23  BUY_SPREAD   Z=-2.45  P&L=$1.85  ✓
14:18  SELL_SPREAD  Z=2.38   P&L=$-1.23 ✗
14:12  BUY_SPREAD   Z=-2.52  P&L=$2.45  ✓
14:05  SELL_SPREAD  Z=2.61   P&L=$0.92  ✓

MARKET DATA
────────────────────────────────────────────────────────────
EUR/USD:  1.07542 (Z=-0.32)
GBP/USD:  1.26584
Corr:     0.72
Spread:   -0.00234

═══════════════════════════════════════════════════════════
Press Ctrl+C to stop
═══════════════════════════════════════════════════════════
```

### Dashboard Refresh Rate

```bash
# Update every 1 second
python run_paper_trading.py --dashboard --refresh-rate 1

# Update every 5 seconds
python run_paper_trading.py --dashboard --refresh-rate 5
```

## Output Files

### Directory Structure

```
paper_trading_results/
└── session_20260331_165851/
    ├── session_report.json       # Full session data
    ├── trades.csv                # All trades
    ├── equity_curve.csv          # Equity over time
    ├── performance.json          # Performance metrics
    └── final_report.txt          # Human-readable report
```

### Session Report JSON

```json
{
  "session_id": "20260331_165851",
  "start_time": "2026-03-31 16:58:51",
  "end_time": "2026-03-31 19:23:06",
  "duration_seconds": 9255,
  "parameters": {
    "initial_capital": 10000,
    "speed": 1.0,
    "strategy": {
      "lookback": 15,
      "entry": 2.2,
      "exit": 0.4,
      "stop_loss": 3.0
    }
  },
  "performance": {
    "final_capital": 10247.50,
    "total_pnl": 247.50,
    "total_return": 0.0248,
    "max_drawdown": 82.30,
    "max_drawdown_pct": 0.0082
  },
  "trades": {
    "total": 47,
    "winning": 26,
    "losing": 21,
    "win_rate": 0.553,
    "profit_factor": 2.31,
    "avg_win": 2.18,
    "avg_loss": -1.42
  }
}
```

### Trades CSV

```csv
trade_id,entry_time,exit_time,direction,entry_z,exit_z,pnl,net_pnl,exit_reason
abc123,2026-03-31 10:15:30,2026-03-31 10:45:45,BUY_SPREAD,-2.45,-0.32,1.85,1.58,EXIT
def456,2026-03-31 11:02:15,2026-03-31 11:35:22,SELL_SPREAD,2.38,0.28,-1.23,-1.50,EXIT
ghi789,2026-03-31 12:18:40,2026-03-31 12:42:55,BUY_SPREAD,-2.52,-0.41,2.45,2.18,EXIT
```

### Final Report

```
═══════════════════════════════════════════════════════════
           PAPER TRADING SESSION REPORT
═══════════════════════════════════════════════════════════

Session ID:       20260331_165851
Start Time:       2026-03-31 16:58:51
End Time:         2026-03-31 19:23:06
Duration:         2 hours 34 minutes

═══════════════════════════════════════════════════════════
CAPITAL SUMMARY
═══════════════════════════════════════════════════════════

Initial Capital:  $10,000.00
Final Capital:    $10,247.50
Total P&L:        +$247.50
Total Return:     +2.48%

Max Equity:       $10,312.40
Min Equity:       $9,917.70
Max Drawdown:     $82.30 (0.80%)

═══════════════════════════════════════════════════════════
TRADE STATISTICS
═══════════════════════════════════════════════════════════

Total Trades:     47
Winning Trades:   26 (55.3%)
Losing Trades:    21 (44.7%)

Gross Profit:     $56.68
Gross Loss:       -$29.84
Net Profit:       $26.84

Profit Factor:    2.31
Avg Win:          $2.18
Avg Loss:         -$1.42
Win/Loss Ratio:   1.54

═══════════════════════════════════════════════════════════
TRADE DIRECTION
═══════════════════════════════════════════════════════════

BUY_SPREAD:
  Trades: 24
  Wins:   14 (58.3%)
  P&L:    $162.40

SELL_SPREAD:
  Trades: 23
  Wins:   12 (52.2%)
  P&L:    $85.10

═══════════════════════════════════════════════════════════
EXIT REASONS
═══════════════════════════════════════════════════════════

Target (EXIT):    38 trades (80.9%)
Stop Loss:        9 trades (19.1%)

═══════════════════════════════════════════════════════════
Z-SCORE STATISTICS
═══════════════════════════════════════════════════════════

Entry Z-Scores:
  Mean:   -0.12
  Min:    -3.45
  Max:    3.38

Exit Z-Scores:
  Mean:   0.05
  Min:    -2.89
  Max:    2.72

═══════════════════════════════════════════════════════════
PERFORMANCE VS BACKTEST
═══════════════════════════════════════════════════════════

                  Paper Trading    Backtest
Win Rate:         55.3%            54.4%
Profit Factor:    2.31             2.27
Avg Win:          $2.18            $2.15
Avg Loss:         -$1.42           -$1.45

Assessment: WITHIN EXPECTATIONS

═══════════════════════════════════════════════════════════
RECOMMENDATIONS
═══════════════════════════════════════════════════════════

✓ Performance aligned with backtest expectations
✓ Win rate above 50% threshold
✓ Profit factor above 1.5 threshold
✓ No significant drawdown issues

Recommendation: CONTINUE PAPER TRADING

═══════════════════════════════════════════════════════════
```

## Monitoring

### Real-Time Monitoring

```bash
# Watch logs in real-time
tail -f logs/paper_trading.log

# Monitor Railway deployment
railway logs --follow
```

### Periodic Checks

```bash
# Check current session
ls -la paper_trading_results/session_*/

# View latest report
cat paper_trading_results/session_*/final_report.txt
```

## Session Analysis

### Python Analysis

```python
import pandas as pd
import json

# Load session
with open('paper_trading_results/session_20260331_165851/session_report.json') as f:
    session = json.load(f)

# Load trades
trades = pd.read_csv('paper_trading_results/session_20260331_165851/trades.csv')

# Analyze
print(f"Win Rate: {session['trades']['win_rate']:.1%}")
print(f"Profit Factor: {session['trades']['profit_factor']:.2f}")

# Plot equity curve
equity = pd.read_csv('paper_trading_results/session_20260331_165851/equity_curve.csv')
equity.plot(x='timestamp', y='equity', title='Equity Curve')
```

### Performance Comparison

```python
# Compare multiple sessions
import os
import pandas as pd

sessions = []
for dir in os.listdir('paper_trading_results'):
    if dir.startswith('session_'):
        with open(f'paper_trading_results/{dir}/session_report.json') as f:
            sessions.append(json.load(f))

# Create comparison table
comparison = pd.DataFrame([
    {
        'session': s['session_id'],
        'return': s['performance']['total_return'],
        'win_rate': s['trades']['win_rate'],
        'profit_factor': s['trades']['profit_factor']
    }
    for s in sessions
])

print(comparison)
```

## Railway Deployment

### Deploy Paper Trading

```bash
# Deploy to Railway
railway up

# Check status
railway status

# View logs
railway logs
```

### Persistent Storage

Paper trading results are ephemeral on Railway. To persist:

```bash
# Option 1: Git commit results
git add paper_trading_results/
git commit -m "Add paper trading results"
git push

# Option 2: Use external storage
# Configure AWS S3 or similar
```

## Best Practices

### 1. Start Small

```bash
# First test: 100 bars
python run_paper_trading.py --bars 100 --speed 10

# If successful, extend
python run_paper_trading.py --bars 1000 --speed 10
```

### 2. Monitor Closely

- Check dashboard regularly
- Review exit reasons
- Watch for unusual patterns

### 3. Compare to Backtest

```
Paper Trading vs Backtest:
- Win rate: Should be within ±5%
- Profit factor: Should be within ±0.3
- Avg trade: Should be similar
```

### 4. Run Multiple Sessions

```bash
# Session 1: Different market conditions
python run_paper_trading.py --bars 5000

# Session 2: Different parameters
python run_paper_trading.py --bars 5000 --entry 2.0
```

### 5. Document Findings

Keep notes on:
- Performance variations
- Parameter sensitivity
- Market conditions
- Any anomalies

## Troubleshooting

### Issue: No Trades Generated

**Cause:** Thresholds too high for current data.

**Solution:**
```bash
# Lower entry threshold
python run_paper_trading.py --entry 1.8

# Check correlation
python -c "from src.data.loader import DataLoader; print(DataLoader().load_multiple(['EURUSD','GBPUSD'])['EURUSD'].corr(DataLoader().load_multiple(['EURUSD','GBPUSD'])['GBPUSD']))"
```

### Issue: High Drawdown

**Cause:** Stop loss too wide or market conditions.

**Solution:**
```bash
# Tighter stop loss
python run_paper_trading.py --stop-loss 2.5

# Smaller capital test
python run_paper_trading.py --capital 5000
```

### Issue: Simulation Too Fast

**Cause:** Speed multiplier too high.

**Solution:**
```bash
# Slow down
python run_paper_trading.py --speed 0.5
```

### Issue: Results Not Saved

**Cause:** Session not properly ended.

**Solution:**
```python
# In code, ensure cleanup
try:
    engine.run(data)
finally:
    tracker.save_session()
```

## Duration Recommendations

| Goal | Duration | Bars (H1) |
|------|----------|-----------|
| Quick validation | 1 week | 168 |
| Standard test | 2-4 weeks | 336-672 |
| Comprehensive | 1-3 months | 720-2160 |

## Next Steps

After successful paper trading:

1. **Analyze Results**: Compare to backtest expectations
2. **Adjust Parameters**: If needed based on performance
3. **Extend Duration**: Run longer for more data
4. **Go Live**: After 2-4 weeks of consistent performance

## References

- [Backtesting Guide](BACKTESTING.md)
- [Strategy Documentation](STRATEGY.md)
- [API Reference](API.md)

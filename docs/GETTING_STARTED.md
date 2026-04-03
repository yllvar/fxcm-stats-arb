# Getting Started

Complete guide to setting up and running the Statistical Arbitrage Trading System.

## Prerequisites

### Required
- Python 3.10 or higher
- pip package manager
- Git

### Optional
- Railway CLI (for cloud deployment)
- FXCM Demo Account (for live data)

## Installation

### 1. Clone Repository

```bash
git clone <repository-url>
cd ForexConnectAPI-master/statistical_arbitrage
```

### 2. Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # macOS/Linux
# or
venv\Scripts\activate  # Windows
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Verify Installation

```bash
python -c "import pandas, numpy, scipy; print('Installation successful!')"
```

## Quick Start

### Option A: Run Backtest (Recommended First)

```bash
python run_backtest.py
```

This runs a quick backtest using historical data and displays performance metrics.

### Option B: Full Analysis

```bash
python run_full_analysis.py
```

This runs:
- Comprehensive backtest
- Walk-forward analysis
- Generates charts and reports

### Option C: Paper Trading

```bash
python run_paper_trading.py --bars 1000 --speed 10
```

Simulates live trading with historical data.

## Data Setup

The system requires H1 (hourly) OHLCV data for:
- EUR/USD
- GBP/USD (or synthetic from GBP/JPY + USD/JPY)

### Expected Directory Structure

```
data/
├── EURUSD/
│   └── ohlcv/
│       └── EURUSD-H1-COMBINED.csv
└── GBPUSD/
    └── ohlcv/
        └── GBPUSD-H1-COMBINED.csv
```

### Data Format

CSV files should have these columns:
```csv
DateTime,Open,High,Low,Close,Volume
2025-04-01 00:00:00,1.07150,1.07180,1.07120,1.07165,1234
```

## Configuration

### Default Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| lookback | 15 | Rolling window for z-score |
| entry | 2.2 | Entry threshold (z-score) |
| exit | 0.4 | Exit threshold (z-score) |
| stop_loss | 3.0 | Stop loss (z-score) |
| min_corr | 0.65 | Minimum correlation |
| position_size | 10000 | Base position in USD |

### Custom Configuration

Create `config/settings.yaml`:

```yaml
strategy:
  lookback: 15
  entry_threshold: 2.2
  exit_threshold: 0.4
  stop_loss: 3.0
  min_correlation: 0.65

risk:
  max_position_size: 0.10  # 10% of capital
  max_daily_loss: 0.03     # 3% of capital
  max_drawdown: 0.10       # 10% of capital

capital:
  initial: 10000
  currency: USD
```

## Running the System

### 1. Backtesting

```bash
# Quick backtest
python run_backtest.py

# Full analysis with charts
python run_full_analysis.py

# Custom parameters
python run_backtest.py --lookback 20 --entry 2.5 --exit 0.5
```

### 2. Paper Trading

```bash
# Basic paper trading
python run_paper_trading.py

# With custom settings
python run_paper_trading.py --bars 5000 --speed 5 --capital 50000

# Dashboard mode
python run_paper_trading.py --dashboard
```

### 3. Railway Deployment

```bash
# Install Railway CLI
npm i -g @railway/cli

# Login
railway login

# Deploy
railway init
railway up
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed Railway setup.

## Output Files

### Backtest Results

```
results/
├── backtest_YYYYMMDD_HHMMSS/
│   ├── backtest_report.json      # Detailed metrics
│   ├── trades.csv                # Trade log
│   ├── equity_curve.csv          # Equity over time
│   └── charts/
│       ├── equity_curve.png
│       ├── drawdown.png
│       └── monthly_returns.png
```

### Paper Trading Results

```
paper_trading_results/
├── session_YYYYMMDD_HHMMSS/
│   ├── session_report.json       # Session summary
│   ├── trades.csv                # All trades
│   ├── performance.json          # Performance metrics
│   └── final_report.txt          # Human-readable report
```

## Performance Metrics

### Key Metrics Explained

| Metric | Good Value | Description |
|--------|------------|-------------|
| Win Rate | > 50% | Percentage of profitable trades |
| Profit Factor | > 1.5 | Gross profit / Gross loss |
| Sharpe Ratio | > 2.0 | Risk-adjusted return |
| Max Drawdown | < 15% | Largest peak-to-trough decline |
| Avg Win/Loss | > 1.5 | Average win / Average loss |

### Expected Performance

Based on backtesting:
- **Win Rate**: 54.4%
- **Profit Factor**: 2.27
- **Sharpe Ratio**: 4.39
- **Monthly Return**: ~0.35%
- **Annual Return**: ~4.2%

## Troubleshooting

### Common Issues

**Import Error**
```
ModuleNotFoundError: No module named 'pandas'
```
Solution: `pip install -r requirements.txt`

**Data Not Found**
```
FileNotFoundError: data/EURUSD/ohlcv/EURUSD-H1-COMBINED.csv
```
Solution: Ensure data files exist in correct location

**Empty Results**
```
No trades executed
```
Solution: Check data quality and strategy parameters

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for more solutions.

## Next Steps

1. **Run Backtest**: Validate strategy with historical data
2. **Analyze Results**: Review performance metrics and charts
3. **Paper Trade**: Test in simulated live environment
4. **Monitor**: Track paper trading performance
5. **Deploy**: Move to Railway for 24/7 operation
6. **Go Live**: After 2-4 weeks of successful paper trading

## Support

- **Documentation**: See `docs/` directory
- **Issues**: Report on GitHub
- **Logs**: Check `logs/` directory

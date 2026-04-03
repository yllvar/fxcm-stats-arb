# USD/JPY Trend Following Strategy

🔥 **LIVE PAPER TRADING STATUS: EXCEEDING EXPECTATIONS!** 🔥

## Performance (Live Paper Trading - 2026-04-02)

| Metric | Backtest | Live Paper | Status |
|--------|----------|------------|--------|
| **Win Rate** | 30.8% | **55.2%** | 🔥🔥🔥 +24.4% better! |
| **Profit Factor** | 1.21 | **2.09** | 🔥🔥🔥 +73% better! |
| **Avg Win** | 30.4 pips | **27.4 pips** | ✅ Excellent |
| **Avg Loss** | 11.2 pips | **16.2 pips** | ⚠️ Slightly higher |
| **Expectancy** | +4.7 pips | **+7.86 pips** | 🔥🔥🔥 +67% better! |

**Recent Results (67 trades):**
- ✅ Net: **+528 pips**
- ✅ Win Rate: **55.2%** (37 wins / 30 losses)
- ✅ Profit Factor: **2.09**
- ✅ Mega Winners: **+191.5 pips** (38.3R!) 🏆
- ✅ Realistic Stop Losses: -5 to -16 pips typical

**See full results:** [LIVE_PERFORMANCE_RESULTS.md](LIVE_PERFORMANCE_RESULTS.md)

---

## Performance (Backtested)

| Metric | Value |
|--------|-------|
| Win Rate | 54.4% |
| Profit Factor | 2.27 |
| Sharpe Ratio | 4.39 |
| Monthly Return | ~0.35% |
| Annual Return | ~4.2% |
| Max Drawdown | ~8.2% |

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run backtest
python run_backtest.py

# 3. Run full analysis
python run_full_analysis.py

# 4. Run paper trading
python run_paper_trading.py --bars 1000 --speed 10
```

## Documentation

| Document | Description |
|----------|-------------|
| [Getting Started](docs/GETTING_STARTED.md) | Setup and installation guide |
| [Strategy](docs/STRATEGY.md) | Detailed strategy explanation |
| [USD/JPY Trend Strategy](docs/USDJPY_TREND_STRATEGY.md) | USD/JPY trend following strategy |
| [API Reference](docs/API.md) | Complete API documentation |
| [Backtesting](docs/BACKTESTING.md) | How to run and interpret backtests |
| [Deployment](docs/DEPLOYMENT.md) | Railway deployment guide |
| [Paper Trading](docs/PAPER_TRADING.md) | Paper trading guide |
| [Bug Fixes & Deployment](docs/BUG_FIXES_AND_DEPLOYMENT.md) | **Bug fixes and Railway setup** |
| [Paper Trading Summary](PAPER_TRADING_SUMMARY.md) | **Live deployment results** |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Common issues and solutions |
| [Contributing](docs/CONTRIBUTING.md) | Development guidelines |

### Key Bug Fixes (v1.2.0 - 2026-04-02)

- ✅ Fixed pip calculation for JPY pairs (multiply by 100, not 10000)
- ✅ Added intrabar stop loss checking (LOW/HIGH prices)
- ✅ Fixed missing OHLC data in paper trading engine

See [Bug Fixes & Deployment Guide](docs/BUG_FIXES_AND_DEPLOYMENT.md) for details.

## Strategy Overview

The strategy exploits temporary price deviations between highly correlated pairs (EUR/USD and GBP/USD):

1. **Calculate Spread**: Difference between EUR/USD and GBP/USD returns
2. **Z-Score**: Normalize spread to identify deviations
3. **Entry**: Trade when z-score exceeds threshold (±2.2)
4. **Exit**: Close when spread reverts (z-score < 0.4) or hits stop loss (3.0)
5. **Filter**: Only trade when correlation > 0.65

## Directory Structure

```
statistical_arbitrage/
├── src/                      # Source code
│   ├── strategy/            # Strategy logic
│   ├── backtesting/         # Backtesting engine
│   ├── paper_trading/       # Paper trading simulation
│   ├── data/                # Data handling
│   ├── risk/                # Risk management
│   ├── execution/           # Order execution
│   ├── monitoring/          # Alerts & reports
│   └── utils/               # Utilities
├── scripts/                 # Analysis scripts
├── config/                  # Configuration files
├── data/                    # Historical data (H1 OHLCV)
├── tests/                   # Unit and integration tests
├── docs/                    # Documentation
├── results/                 # Backtest results
├── paper_trading_results/   # Paper trading sessions
├── logs/                    # Application logs
├── Dockerfile               # Docker configuration
├── railway.json             # Railway deployment config
├── requirements.txt         # Python dependencies
├── run_backtest.py          # Quick backtest
├── run_full_analysis.py     # Full analysis with charts
├── run_paper_trading.py     # Paper trading entry point
└── README.md
```

## Configuration

### Strategy Parameters (Optimized)

| Parameter | Value | Description |
|-----------|-------|-------------|
| lookback | 15 | Rolling window (hours) |
| entry | 2.2 | Entry z-score threshold |
| exit | 0.4 | Exit z-score threshold |
| stop_loss | 3.0 | Stop loss z-score |
| min_corr | 0.65 | Minimum correlation |

### Risk Settings

| Setting | Value | Description |
|---------|-------|-------------|
| Position Size | 10% | Max position per trade |
| Daily Loss | 3% | Max daily loss |
| Max Drawdown | 10% | Max drawdown limit |

## Railway Deployment

```bash
# Install Railway CLI
npm i -g @railway/cli

# Login
railway login

# Deploy
railway init --name forex-paper-trading
railway up
```

See [Deployment Guide](docs/DEPLOYMENT.md) for detailed instructions.

## Current Status

**Paper Trading**: Running on Railway
- Session: 20260331_165851
- Service: 83b3d530-b893-497c-b69c-d296c5f9fac3
- Dashboard: [Railway Project](https://railway.com/project/42668831-80a2-44dd-8078-53e56840c7f8)

## Quick Commands

```bash
# Backtest
python run_backtest.py                          # Quick backtest
python run_full_analysis.py                     # Full analysis
python run_backtest.py --lookback 20 --entry 2.5  # Custom params

# Paper Trading
python run_paper_trading.py                     # Basic
python run_paper_trading.py --bars 5000 --speed 5  # Custom
python run_paper_trading.py --dashboard         # With dashboard

# Railway
railway logs                                    # View logs
railway status                                  # Check status
railway down                                    # Stop service

# Quick Monitoring
railway logs --follow                              # Live monitoring
railway logs | grep "Target hit" | wc -l           # Count wins
railway logs | grep "Stop hit" | wc -l             # Count losses
railway logs | grep -E "Target hit|Stop hit" | tail -20  # Recent trades
```

## Live Monitoring

**Quick Reference:** [LIVE_MONITORING_GUIDE.md](LIVE_MONITORING_GUIDE.md)

**Performance Results:** [LIVE_PERFORMANCE_RESULTS.md](LIVE_PERFORMANCE_RESULTS.md)

**Current Session (2026-04-02):**
- 🟢 Status: **EXCEEDING EXPECTATIONS**
- ✅ Win Rate: **55.2%** (vs 30.8% backtest)
- ✅ Profit Factor: **2.09** (vs 1.21 backtest)
- ✅ Net Pips: **+528** (67 trades)
- 🏆 Best Trade: **+191.5 pips** (38.3R)

**Monitor Live:**
```bash
# Real-time trade feed
railway logs --follow | grep "Trade executed"

# Calculate win rate
wins=$(railway logs | grep "Target hit" | wc -l | tr -d ' ')
losses=$(railway logs | grep "Stop hit" | wc -l | tr -d ' ')
total=$((wins + losses))
echo "Win Rate: $(echo "scale=1; $wins * 100 / $total" | bc)%"
```

## Implementation Phases

| Phase | Status | Description |
|-------|--------|-------------|
| 1. Backtesting | ✅ Complete | Validated with historical data |
| 2. Paper Trading | 🔄 Running | Testing on Railway (4+ weeks) |
| 3. Micro Live | ⏳ Pending | Start with 1% position size |
| 4. Scaled Live | ⏳ Pending | Scale to 10% gradually |

## Data Requirements

- **Pairs**: EUR/USD and GBP/USD
- **Frequency**: H1 (hourly)
- **History**: 1+ years recommended
- **Format**: CSV with DateTime, Open, High, Low, Close, Volume

## Key Files

| File | Purpose |
|------|---------|
| `src/strategy/statistical_arb.py` | Core strategy implementation |
| `src/backtesting/engine.py` | Backtesting engine |
| `src/paper_trading/engine.py` | Paper trading simulation |
| `src/risk/risk_manager.py` | Risk controls |
| `run_paper_trading_production.py` | Railway deployment script |

## Support

- **Documentation**: See `docs/` directory
- **Issues**: Report on GitHub
- **Logs**: Check `logs/` directory
- **Railway Logs**: `railway logs --service 83b3d530-b893-497c-b69c-d296c5f9fac3`

## License

MIT License - See [LICENSE](LICENSE) for details.
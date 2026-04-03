# Documentation Index

Complete documentation for the Statistical Arbitrage Trading System.

## Quick Navigation

### Getting Started
| Document | Description | Read Time |
|----------|-------------|-----------|
| [Getting Started](GETTING_STARTED.md) | Installation, setup, and first steps | 10 min |
| [Quick Reference](#quick-reference) | Common commands and parameters | 2 min |

### Core Concepts
| Document | Description | Read Time |
|----------|-------------|-----------|
| [Strategy](STRATEGY.md) | Detailed explanation of the trading strategy | 15 min |
| [Backtesting](BACKTESTING.md) | How to run and interpret backtests | 20 min |
| [Paper Trading](PAPER_TRADING.md) | Simulated live trading guide | 15 min |

### Technical Reference
| Document | Description | Read Time |
|----------|-------------|-----------|
| [API Reference](API.md) | Complete API documentation | 30 min |
| [Deployment](DEPLOYMENT.md) | Railway deployment guide | 15 min |

### Support
| Document | Description | Read Time |
|----------|-------------|-----------|
| [Troubleshooting](TROUBLESHOOTING.md) | Common issues and solutions | 10 min |
| [Contributing](CONTRIBUTING.md) | Development guidelines | 15 min |

---

## Quick Reference

### Common Commands

```bash
# Installation
pip install -r requirements.txt

# Backtesting
python run_backtest.py                          # Quick backtest
python run_full_analysis.py                     # Full analysis with charts

# Paper Trading
python run_paper_trading.py                     # Basic paper trading
python run_paper_trading.py --bars 5000 --speed 10  # Custom settings
python run_paper_trading.py --dashboard         # With live dashboard

# Railway Deployment
railway login                                   # Login to Railway
railway init --name forex-paper-trading         # Initialize project
railway up                                      # Deploy
railway logs                                    # View logs
railway status                                  # Check status
```

### Strategy Parameters

| Parameter | Default | Range | Description |
|-----------|---------|-------|-------------|
| lookback | 15 | 10-50 | Rolling window (hours) |
| entry | 2.2 | 1.5-3.0 | Entry z-score threshold |
| exit | 0.4 | 0.2-1.0 | Exit z-score threshold |
| stop_loss | 3.0 | 2.5-4.0 | Stop loss z-score |
| min_corr | 0.65 | 0.5-0.8 | Minimum correlation |

### Performance Metrics

| Metric | Target | Description |
|--------|--------|-------------|
| Win Rate | > 50% | Percentage of profitable trades |
| Profit Factor | > 1.5 | Gross profit / Gross loss |
| Sharpe Ratio | > 2.0 | Risk-adjusted return |
| Max Drawdown | < 15% | Largest peak-to-trough decline |

---

## Documentation by Role

### For Traders
1. [Getting Started](GETTING_STARTED.md) - Set up the system
2. [Strategy](STRATEGY.md) - Understand how it works
3. [Paper Trading](PAPER_TRADING.md) - Test without risk
4. [Troubleshooting](TROUBLESHOOTING.md) - Fix issues

### For Developers
1. [Getting Started](GETTING_STARTED.md) - Development setup
2. [API Reference](API.md) - Code documentation
3. [Contributing](CONTRIBUTING.md) - Development guidelines
4. [Deployment](DEPLOYMENT.md) - Deploy to production

### For Quantitative Analysts
1. [Strategy](STRATEGY.md) - Mathematical model
2. [Backtesting](BACKTESTING.md) - Validation methodology
3. [API Reference](API.md) - Implementation details

---

## Learning Path

### Beginner Path
```
1. Getting Started → Install and run first backtest
2. Strategy → Understand the trading logic
3. Paper Trading → Test in simulated environment
4. Troubleshooting → Fix any issues
```

### Intermediate Path
```
1. Backtesting → Learn validation methodology
2. API Reference → Understand the codebase
3. Deployment → Deploy to Railway
4. Contributing → Make improvements
```

### Advanced Path
```
1. Strategy (Mathematical Model section)
2. API Reference (Strategy Module)
3. Backtesting (Optimization section)
4. Contributing (Coding Standards)
```

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Trading System                            │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │  Strategy   │  │  Risk Mgmt  │  │  Execution  │        │
│  │  Module     │  │  Module     │  │  Module     │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
│         │                │                │                 │
│         └────────────────┼────────────────┘                 │
│                          │                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Backtesting Engine                      │   │
│  └─────────────────────────────────────────────────────┘   │
│                          │                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Paper Trading Engine                    │   │
│  └─────────────────────────────────────────────────────┘   │
│                          │                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              Data Layer                              │   │
│  │  - Historical Data (H1 OHLCV)                       │   │
│  │  - Real-time Stream Simulation                      │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## Key Concepts

### Statistical Arbitrage
A trading strategy that exploits temporary price deviations between correlated assets, assuming the spread will revert to its historical mean.

### Z-Score
A measure of how many standard deviations a data point is from the mean. Used to identify trading opportunities.

### Pairs Trading
A market-neutral strategy that matches a long position with a short position in two highly correlated instruments.

### Mean Reversion
The theory that prices and returns eventually move back toward the mean or average.

---

## File Locations

### Source Code
```
src/
├── strategy/          # Strategy implementation
├── backtesting/       # Backtesting engine
├── paper_trading/     # Paper trading simulation
├── data/              # Data handling
├── risk/              # Risk management
├── execution/         # Order execution
├── monitoring/        # Monitoring and alerts
└── utils/             # Utility functions
```

### Configuration
```
config/
├── settings.yaml      # Main configuration
├── backtest.yaml      # Backtest settings
└── deployment.yaml    # Deployment settings
```

### Results
```
results/               # Backtest results
paper_trading_results/ # Paper trading sessions
logs/                  # Application logs
```

---

## FAQ

### How long should I paper trade?
Recommended: 2-4 weeks or 100+ trades to validate performance.

### What's the minimum capital?
Recommended: $10,000 for meaningful position sizing.

### Can I trade other pairs?
Currently optimized for EUR/USD vs GBP/USD. Other pairs require re-optimization.

### How often should I update parameters?
Monitor weekly. Re-optimize monthly or when correlation drops below 0.6.

### Is this strategy profitable?
Backtested win rate: 58.4%, Profit factor: 1.18. Past performance doesn't guarantee future results.

---

## Support

### Documentation Issues
- Check [Troubleshooting](TROUBLESHOOTING.md) first
- Search existing GitHub issues
- Create new issue with details

### Technical Support
- Review [API Reference](API.md)
- Check application logs in `logs/`
- Railway logs: `railway logs`

### Trading Questions
- Study [Strategy](STRATEGY.md) documentation
- Review backtest results in `results/`
- Analyze paper trading sessions in `paper_trading_results/`

---

## Version

Current Version: **1.0.0**

See [CHANGELOG.md](../CHANGELOG.md) for version history.

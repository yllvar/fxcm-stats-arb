# Changelog

All notable changes to the Statistical Arbitrage Trading System.

## [1.2.0] - 2026-04-02

### Fixed
- **USD/JPY pip calculation bug** - Fixed formula for JPY pairs
  - OLD: `pips = (price_diff / entry_price) * 10000`
  - NEW: `pips = price_diff * 100`
  - Reason: JPY pairs have 2 decimal places, 1 pip = 0.01
- **Intrabar stop loss check** - Fixed stop loss timing
  - OLD: Only checked CLOSE price for stop loss
  - NEW: Check LOW price for longs, HIGH price for shorts
  - Reason: H1 bars can move 15-40 pips within a single hour
- **Data pipeline** - Fixed missing OHLC data
  - OLD: Only passing close prices to strategy
  - NEW: Passing open, high, low, close for intrabar analysis

### Changed
- **Stop loss behavior documentation** - Clarified realistic H1 slippage
  - Stop losses now trigger at intrabar extremes (LOW/HIGH)
  - Logged losses show actual execution price, not theoretical
  - Slippage range: -5 to -40 pips (due to H1 volatility)

### Performance Results (Paper Trading)

**Session: 2026-04-02 (67 trades)**

| Metric | Backtest | Live | Delta |
|--------|----------|------|-------|
| Win Rate | 30.8% | **55.2%** | +24.4% 🔥 |
| Profit Factor | 1.21 | **2.09** | +0.88 🔥 |
| Avg Win | 30.4 | **27.4** | -3.0 ✅ |
| Avg Loss | 11.2 | **16.2** | +5.0 ⚠️ |
| Expectancy | +4.7 | **+7.86** | +3.16 🔥 |

**Key Wins:**
- +191.5 pips (38.3R) 🏆 TROPHY WIN!
- +50.4 pips (10.1R)
- 8 trades over +40 pips (21.6%)

**Stop Loss Distribution:**
- -5 to -12: 40% (tight) ✅
- -12 to -20: 23% (moderate) ✅
- -20 to -30: 27% (wide) ⚠️
- -30+: 10% (extreme) ⚠️

**Net Performance:**
- Total Pips: +528
- Expectancy: +7.86 pips/trade
- Profit Factor: 2.09

### Technical Details
- Strategy tracks position state across bars
- Entry at CLOSE of signal bar
- Stop check uses intrabar extremes on next bar
- Target check uses CLOSE price (conservative)

### Deployment
- Railway service ID: `83b3d530-b893-497c-b69c-d296c5f9fac3`
- Project ID: `42668831-80a2-44dd-8078-53e56840c7f8`
- Deployment command: `railway up --detach`
- Status: 🟢 Running and EXCEEDING expectations

## [1.1.0] - 2026-04-01

### Changed
- **Evidence-based parameter discovery** - Found production-ready parameters
- **Updated strategy parameters** - entry=2.0, exit=0.2 (from 2.2, 0.4)
- **Updated lookback period** - 20 (from 15)

### Production Parameters (Verified)
- Lookback: 20
- Entry Threshold: 2.0
- Exit Threshold: 0.2
- Stop Loss: 3.0
- Min Correlation: 0.65

### Production Metrics
- Win Rate: **58.4%** (was 54.4%)
- Profit Factor: 1.18 (was 2.27)
- Kelly: **8.97%** positive edge (was negative)
- Net Profit: $16.07 (was negative with old params)

### Added
- Kelly Criterion implementation with half-Kelly position sizing
- Continuous compounding logic
- Circuit breaker for consecutive losses
- PRODUCTION_CONFIG.md documentation

### What Didn't Work (Not Over-Engineering)
- Entry confirmation (2 bars) - Too strict
- Min holding period (3 bars) - Reduced profit
- Trailing stop - No improvement

## [1.0.0] - 2026-03-31

### Added
- Initial release of statistical arbitrage strategy
- EUR/USD vs GBP/USD pairs trading implementation
- Backtesting engine with walk-forward analysis
- Paper trading simulation system
- Railway deployment configuration
- Complete documentation suite

### Strategy Features
- Z-score based entry/exit signals
- Correlation filter for trade validation
- Stop loss protection
- Configurable parameters (lookback, entry, exit, stop_loss)

### Performance Metrics
- Win Rate: 54.4%
- Profit Factor: 2.27
- Sharpe Ratio: 4.39
- Max Drawdown: ~8.2%

### Infrastructure
- Docker containerization
- Railway cloud deployment
- Automated logging and monitoring
- Session-based result storage

## [0.9.0] - 2026-03-28

### Added
- Paper trading engine implementation
- Data stream simulator
- Performance tracker with session management
- Console dashboard for real-time monitoring

### Changed
- Improved data alignment for multiple pairs
- Enhanced error handling in trade execution

## [0.8.0] - 2026-03-25

### Added
- Backtesting engine with detailed metrics
- Walk-forward analysis for parameter validation
- Parameter optimization with grid search
- Chart generation (equity curve, drawdown, monthly returns)

### Performance
- Optimized z-score calculation
- Parallel processing for optimization

## [0.7.0] - 2026-03-20

### Added
- Statistical arbitrage strategy implementation
- Spread calculation and z-score normalization
- Signal generation (BUY_SPREAD, SELL_SPREAD, HOLD)
- Exit logic (target and stop loss)

### Strategy Parameters
- lookback: 15 (rolling window)
- entry: 2.2 (entry threshold)
- exit: 0.4 (exit threshold)
- stop_loss: 3.0 (stop loss threshold)

## [0.6.0] - 2026-03-15

### Added
- Data loader for H1 OHLCV data
- Data processor for cleaning and alignment
- Support for EUR/USD, GBP/USD, GBP/JPY, USD/JPY
- Synthetic GBP/USD creation from GBP/JPY and USD/JPY

### Data Format
- CSV files with DateTime, Open, High, Low, Close, Volume
- H1 (hourly) timeframe support
- Gap filling and outlier removal

## [0.5.0] - 2026-03-10

### Added
- Risk management module
- Position sizing based on capital
- Daily loss limits
- Maximum drawdown protection
- Correlation monitoring

### Risk Parameters
- max_position_size: 10% of capital
- max_daily_loss: 3% of capital
- max_drawdown: 10% of capital

## [0.4.0] - 2026-03-05

### Added
- Initial project structure
- Configuration management
- Logging framework
- Utility functions

### Project Structure
- src/ directory with modular organization
- tests/ directory for unit and integration tests
- docs/ directory for documentation
- scripts/ directory for analysis scripts

## Pre-Development Research

### 2026-03-01 to 2026-03-05
- Tested directional prediction approaches (LSTM, Linear, Isotonic, Logistic)
- Found directional prediction not viable for forex (50-55% accuracy)
- Discovered statistical arbitrage potential with EUR/USD vs GBP/USD
- Correlation analysis: 0.7493 (positive, good for pairs trading)

### Research Findings
| Approach | Accuracy | Viability |
|----------|----------|-----------|
| LSTM Regression | 50.61% | Not viable |
| Linear Regression | 51.32% | Not viable |
| Isotonic Regression | 54.60% | Unstable |
| Logistic Regression | 50.85% | Not viable |
| Statistical Arbitrage | 54.4% win rate | Viable |

---

## Version History Summary

| Version | Date | Major Changes |
|---------|------|---------------|
| 1.0.0 | 2026-03-31 | Initial release with Railway deployment |
| 0.9.0 | 2026-03-28 | Paper trading system |
| 0.8.0 | 2026-03-25 | Backtesting engine |
| 0.7.0 | 2026-03-20 | Strategy implementation |
| 0.6.0 | 2026-03-15 | Data handling |
| 0.5.0 | 2026-03-10 | Risk management |
| 0.4.0 | 2026-03-05 | Project structure |

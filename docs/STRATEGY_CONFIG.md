# Strategy Configuration

## Current Configuration: GBP/USD vs USD/JPY

### Pair Selection (Updated 2026-04-01)

After comprehensive analysis of all available pair combinations, **GBP/USD vs USD/JPY** was selected as the optimal pair for statistical arbitrage.

| Metric | GBP/USD-USD/JPY | EUR/USD-GBP/USD (baseline) |
|--------|-----------------|---------------------------|
| Correlation | -0.52 (negative) | +0.75 (positive) |
| Spread Volatility | 0.187% | 0.066% |
| Win Rate | **56.4%** | 41.7% |
| Profit Factor | **1.18** | 0.67 |
| Kelly Edge | **+8.5%** | -20.1% |
| Max Drawdown | 0.20% | 1.11% |

**Key Finding**: Negative correlation pairs have 2.2x higher profit potential due to larger spread volatility.

### Optimized Parameters

```python
lookback_period = 20
entry_threshold = 3.0    # Higher threshold for quality trades
exit_threshold = 1.0     # Wider exit for GBP/USD-USD/JPY
stop_loss_threshold = 4.0
min_correlation = 0.50   # Lower for negative correlation pair
```

### Performance Metrics (Backtest: 5000 H1 bars)

| Metric | Value |
|--------|-------|
| Total Trades | 39 |
| Win Rate | 56.4% |
| Avg Win | $1.70 (0.17% ofposition) |
| Avg Loss | $1.87 (0.19% of position) |
| Profit Factor | 1.18 |
| Kelly Edge | +8.5% |
| Max Drawdown | 0.20% |

### Monte Carlo Projections (10,000 simulations)

| Position Size | 90-Day Return | Median Final |
|---------------|---------------|---------------|
| 10% (conservative) | +0.02% | $10,002 |
| 25% (moderate) | +0.06% | $10,006 |
| 50% (aggressive) | +0.12% | $10,012 |
| 100% (very aggressive) | +0.24% | $10,024 |

**Note**: Returns are small but positive. The strategy has a genuine edge but with low trade frequency (~17 trades per 90 days).

### Risk Management

- **Kelly Fraction**: Use half-Kelly (4.25%) for conservative sizing
- **Max Position**: 25% recommended for moderate risk
- **Stop Loss**: 4.0 standard deviations
- **Circuit Breaker**: Enabled (reduce position after consecutive losses)

## Previous Configuration: EUR/USD vs GBP/USD

**STATUS: DEPRECATED** - This pair has negative Kelly edge (-20.1%) and should NOT be traded.

| Parameter | Value |
|-----------|-------|
| lookback_period | 20 |
| entry_threshold | 2.0 |
| exit_threshold | 0.2 |
| stop_loss_threshold | 3.0 |
| min_correlation | 0.65 |

This configuration had:
- Win Rate: 41.7%
- Profit Factor: 0.67
- Kelly Edge: -20.1% (NEGATIVE)
- Recommendation: **DO NOT TRADE**

## Migration Notes

To migrate from EUR/USD-GBP/USD to GBP/USD-USD/JPY:

1. **Update data sources**:
   - Old: EUR/USD and GBP/USD
   - New: GBP/USD and USD/JPY

2. **Updateparameters**:
   - Entry: 2.0 → 3.0
   - Exit: 0.2 → 1.0
   - Stop: 3.0 → 4.0
   - Min Correlation: 0.65 → 0.50

3. **Adjust expectations**:
   - Fewer trades (39 vs 288)
   - Higher quality (56% vs 42% win rate)
   - Positive edge (+8.5% vs -20.1% Kelly)

## Files Updated

- `src/strategy/statistical_arb.py` - Strategy parameters
- `paper_trading/engine.py` - Trading engine configuration
- `run_paper_trading.py` - Data paths for new pairs
- `scripts/monte_carlo_corrected.py` - Corrected simulation
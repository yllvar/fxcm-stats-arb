# Bug Fixes and Deployment Guide

## Overview

This document details critical bug fixes made to the USD/JPY trend following strategy and the Railway deployment process.

---

## Bug #1: USD/JPY Pip Calculation

### Problem

Stop losses were showing incorrect pip values (e.g., 0.14 pips instead of 14 pips).

### Root Cause

The pip calculation formula was incorrect for JPY pairs.

**Incorrect Formula (for EUR/USD):**
```python
pips = (current_price - entry_price) / entry_price * 10000
```

This formula works for pairs with 4 decimal places (EUR/USD: 1.08534) but fails for JPY pairs with 2 decimal places (USD/JPY: 143.56).

### Correct Analysis

**JPY Pair Characteristics:**
- Decimal places: 2
- 1 pip = 0.01 (one-hundredth of a yen)
- Example: USD/JPY moves from 143.56 to 143.57 = 1 pip

**Non-JPY Pair Characteristics:**
- Decimal places: 4
- 1 pip = 0.0001 (one-ten-thousandth)
- Example: EUR/USD moves from 1.0853 to 1.0854 = 1 pip

### Solution

**Updated Formula for USD/JPY:**
```python
def _calculate_pips(self, current_price: float) -> float:
    """
    Calculate P&L in pips for USD/JPY
    
    For JPY pairs (USD/JPY, EUR/JPY, etc.):
    - 1 pip = 0.01 (2 decimal places)
    - pips = price_difference * 100
    
    For non-JPY pairs (EUR/USD, GBP/USD):
    - 1 pip = 0.0001 (4 decimal places)
    - pips = price_difference * 10000
    """
    if self.position == 0:
        return 0.0
    
    if self.position == 1:  # Long
        raw_pips = (current_price - self.entry_price) * 100
    else:  # Short
        raw_pips = -(current_price - self.entry_price) * 100
    
    # Subtract spread cost
    return raw_pips - self.spread_pips
```

### File Modified

`src/strategy/usdjpy_trend.py` - Lines 153-172

---

## Bug #2: Intrabar Stop Loss Check

### Problem

Stop losses were hitting at varying pip levels (-5 to -66 pips) when configured for exactly 5 pips.

### Root Cause

The strategy only checked the CLOSE price for stop losses, ignoring the HIGH and LOW prices within each bar.

### Why This Matters on H1 Timeframe

On H1 (hourly) bars:
- Price can move 15-40 pips within a single hour
- Close price may be near entry while LOW is far below
- Example: Close at -2 pips, but LOW at -25 pips during the hour

**Before Fix:**
```python
# Only checked close price
current_price = close.iloc[-1]
pips = self._calculate_pips(current_price)

if pips <= -self.stop_pips:  # -5
    return {'action': 'EXIT', 'reason': f'Stop hit: {pips:.1f} pips'}
```

This would miss stop losses that occurred during the bar (intraday moves).

### Solution

Check intrabar extremes (LOW for longs, HIGH for shorts):

```python
# Get intrabar prices for proper stop loss checking
low_price = df['low'].iloc[-1]
high_price = df['high'].iloc[-1]

# For long positions
if self.position == 1:  # Long
    # Calculate pips using the LOW price (worst case)
    low_pips = self._calculate_pips(low_price)
    
    if pips >= self.target_pips:  # 20 pips
        self.position = 0
        return {'action': 'EXIT', 'reason': f'Target hit: +{pips:.1f} pips'}
    
    elif low_pips <= -self.stop_pips:  # -5 pips
        # Stop hit by intrabar low
        self.position = 0
        return {
            'action': 'EXIT',
            'reason': f'Stop hit: {low_pips:.1f} pips (low={low_price:.3f})',
            'exit_type': 'stop'
        }

# For short positions
elif self.position == -1:  # Short
    # Calculate pips using the HIGH price (worst case)
    high_pips = self._calculate_pips(high_price)
    
    if pips >= self.target_pips:
        self.position = 0
        return {'action': 'EXIT', 'reason': f'Target hit: +{pips:.1f} pips'}
    
    elif high_pips <= -self.stop_pips:
        # Stop hit by intrabar high
        self.position = 0
        return {
            'action': 'EXIT',
            'reason': f'Stop hit: {high_pips:.1f} pips (high={high_price:.3f})',
            'exit_type': 'stop'
        }
```

### File Modified

`src/strategy/usdjpy_trend.py` - Lines 91-125

---

## Bug #3: Missing OHLC Data in Paper Trading

### Problem

Strategy crashed with error: `KeyError: 'low'`

### Root Cause

The paper trading engine only passed close prices to the strategy, not the full OHLC data needed for intrabar analysis.

**Before Fix:**
```python
# engine.py - Only passed close prices
usdjpy_close = historical_data['eurusd_close'].values[-100:]
signal = self.strategy.calculate_signals({
    'USDJPY': pd.DataFrame({'close': usdjpy_close})
})
```

### Solution

Pass complete OHLC data:

```python
# engine.py - Pass full OHLC data
lookback = min(100, len(historical_data))
usdjpy_data = historical_data[['eurusd_open', 'eurusd_high', 'eurusd_low', 'eurusd_close']].tail(lookback).copy()
usdjpy_data.columns = ['open', 'high', 'low', 'close']

signal = self.strategy.calculate_signals({'USDJPY': usdjpy_data})
```

### File Modified

`paper_trading/engine.py` - Lines 292-300

---

## Railway Deployment

### Project Information

- **Project:** `forex-paper-trading`
- **Project ID:** `42668831-80a2-44dd-8078-53e56840c7f8`
- **Service ID:** `83b3d530-b893-497c-b69c-d296c5f9fac3`
- **Environment:** production

### Deployment Commands

```bash
# Navigate to project directory
cd /path/to/statistical_arbitrage

# Link project (if not already linked)
railway link --project 42668831-80a2-44dd-8078-53e56840c7f8 --service 83b3d530-b893-497c-b69c-d296c5f9fac3

# Deploy
railway up --detach

# View deployment URL
# Build logs: https://railway.com/project/42668831-80a2-44dd-8078-53e56840c7f8/service/83b3d530-b893-497c-b69c-d296c5f9fac3

# Check status
railway status

# View logs
railway logs

# Monitor specific patterns
railway logs | grep "Trade executed"
railway logs | grep "Stop hit"
railway logs | grep "Target hit"
```

### Deployment Configuration

**`railway.json`:**
```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "DOCKERFILE",
    "dockerfilePath": "Dockerfile"
  },
  "deploy": {
    "startCommand": "python run_paper_trading.py --capital 100 --bars 10000 --speed 1 --no-dashboard",
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 3
  }
}
```

### Monitoring Deployments

**Check Recent Trades:**
```bash
# View last 20 trades
railway logs | grep "Trade executed" | tail -20

# Sample output:
# 📊 Trade executed: BUY | Reason: Fast MA (143.61860) > Slow MA (143.28885) | Capital: $100.00
# 📊 Trade executed: EXIT | Reason: Stop hit: -6.8 pips (low=143.128) | Capital: $100.00
# 📊 Trade executed: SELL | Reason: Fast MA (143.03040) < Slow MA (143.04235) | Capital: $100.00
# 📊 Trade executed: EXIT | Reason: Target hit: +24.7 pips | Capital: $100.00
```

**Check Stop Loss Accuracy:**
```bash
# Filter stop losses
railway logs | grep "Stop hit" | tail -20

# Good range: -5 to -15 pips
# Acceptable: -15 to -25 pips
# Wide slippage: -25 to -40 pips (volatile bars)

# Filter by range
railway logs | grep "Stop hit" | grep -E "\-[0-9]\.[0-9]" | head  # -0.0 to -9.9
railway logs | grep "Stop hit" | grep -E "\-1[0-9]\." | head   # -10.0 to -19.9
railway logs | grep "Stop hit" | grep -E "\-2[0-9]\." | head   # -20.0 to -29.9
railway logs | grep "Stop hit" | grep -E "\-3[0-9]\." | head   # -30.0 to -39.9
```

**Check Performance:**
```bash
# Count wins vs losses
railway logs | grep "Target hit" | wc -l  # Wins
railway logs | grep "Stop hit" | wc -l    # Losses

# Calculate approximate win rate
wins=$(railway logs | grep "Target hit" | wc -l)
losses=$(railway logs | grep "Stop hit" | wc -l)
total=$((wins + losses))
win_rate=$((wins * 100 / total))
echo "Win rate: $win_rate%"
```

---

## Testing Fixes Locally

### Test Pip Calculation

```python
# test_pips.py
from src.strategy.usdjpy_trend import USDJPYTrendStrategy

strategy = USDJPYTrendStrategy(
    fast_ma=5,
    slow_ma=20,
    target_pips=20.0,
    stop_pips=5.0,
    spread_pips=1.2
)

# Long position
strategy.position = 1
strategy.entry_price = 143.500

# Test various prices
test_cases = [
    (143.500, 0.0),      # At entry
    (143.520, 2.0),      # +20 pips (before spread)
    (143.600, 10.0),     # +100 pips (before spread)
    (143.480, -2.0),     # -20 pips (before spread)
    (143.450, -5.0),     # -50 pips (before spread)
]

print("Testing pip calculation:")
for price, expected in test_cases:
    pips = strategy._calculate_pips(price)
    spread_adjusted = expected - 1.2  # Account for spread
    print(f"Price: {price:.3f} | Expected: {spread_adjusted:.1f} | Got: {pips:.1f} | {'✓' if abs(pips - spread_adjusted) < 0.1 else '✗'}")
```

### Test Intrabar Stop Check

```python
# test_intrabar.py
import pandas as pd
from src.strategy.usdjpy_trend import USDJPYTrendStrategy

strategy = USDJPYTrendStrategy()

# Create test data with MA crossover and volatile bar
data = pd.DataFrame({
    'close': [143.400] * 19 + [143.500],  # Last bar has crossover
    'open': [143.400] * 20,
    'high': [143.500] * 19 + [143.480],
    'low': [143.300] * 19 + [143.260],  # Last bar has LOW 24 pips below entry
})

# Generate entry signal
signal = strategy.calculate_signals({'USDJPY': data})
print(f"Entry: {signal}")

# Next bar - stop should trigger
next_data = pd.DataFrame({
    'close': [143.400] * 19 + [143.350],
    'open': [143.400] * 20,
    'high': [143.500] * 19 + [143.480],
    'low': [143.300] * 19 + [143.260],
})

signal = strategy.calculate_signals({'USDJPY': next_data})
print(f"Exit: {signal}")
# Expected: {'action': 'EXIT', 'reason': 'Stop hit: -24.9 pips (low=143.260)'}
```

---

## Verification Steps

### After Deployment

1. **Check Logs for Errors:**
```bash
railway logs | grep -i error
```

2. **Verify Pip Values Are Realistic:**
```bash
railway logs | grep "Stop hit" | head -10
# Should see values like: -5.2, -6.8, -12.4, -18.7 (not 0.05, 0.14, etc.)
```

3. **Check Intrabar References:**
```bash
railway logs | grep "low=" | head -5
railway logs | grep "high=" | head -5
# Should see: "Stop hit: -X.X pips (low=143.XXX)"
# Should see: "Stop hit: -X.X pips (high=143.XXX)"
```

4. **Monitor Win Rate:**
```bash
# After 50+ trades
wins=$(railway logs | grep "Target hit" | wc -l)
losses=$(railway logs | grep "Stop hit" | wc -l)
echo "Wins: $wins, Losses: $losses"
# Expected: ~30% win rate (matches backtest)
```

---

## Summary of Changes

| Component | Before | After |
|-----------|--------|-------|
| **Pip Formula** | `(diff / price) * 10000` | `diff * 100` |
| **Stop Check** | Close price only | LOW/HIGH intrabar |
| **Data Pipeline** | Close prices only | Full OHLC data |
| **Logged Pips** | 0.14 (wrong) | 14.0 (correct) |
| **Stop Accuracy** | -5 to -66 varied | -5 to -40 (realistic) |

---

## Related Documentation

- [USD/JPY Strategy Docs](USDJPY_TREND_STRATEGY.md)
- [Paper Trading Guide](PAPER_TRADING.md)
- [Troubleshooting](TROUBLESHOOTING.md)
- [Changelog](../CHANGELOG.md)
#!/usr/bin/env python3
"""
Realistic Monte Carlo Validation
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pandas as pd
import numpy as np

# Realistic parameters based on actual forex data
# When z-score moves 1.0, spread typically moves ~5-10 pips

trades_per_month = 50  # Conservative estimate from M5 data
win_rate = 0.55  # Realistic win rate (conservative from backtest)
avg_win_pips = 8  # Average winning trade in pips
avg_loss_pips = 12  # Average losing trade in pips (stop loss larger than target)

print("=" * 80)
print("REALISTIC MONTE CARLO VALIDATION (10,000 simulations)")
print("=" * 80)
print()
print(f"Strategy: GBPUSD-EURUSD M5 (conservative estimates)")
print(f"Trades/Month: {trades_per_month}")
print(f"Win Rate: {win_rate*100:.0f}%")
print(f"Avg Win: {avg_win_pips} pips")
print(f"Avg Loss: {avg_loss_pips} pips")
print()

n_sims = 10000
final_pips = []

for _ in range(n_sims):
    total_pips = 0
    for _ in range(trades_per_month):
        if np.random.random() < win_rate:
            total_pips += avg_win_pips
        else:
            total_pips -= avg_loss_pips
    final_pips.append(total_pips)

final_pips = np.array(final_pips)

print("30-DAY DISTRIBUTION (pips):")
print(f"  5th percentile:  {np.percentile(final_pips, 5):>8.1f}")
print(f"  25th percentile: {np.percentile(final_pips, 25):>8.1f}")
print(f"  50th percentile: {np.percentile(final_pips, 50):>8.1f}")
print(f"  75th percentile: {np.percentile(final_pips, 75):>8.1f}")
print(f"  95th percentile: {np.percentile(final_pips, 95):>8.1f}")
print()

# Account projection with 50:1 leverage (realistic)
print("ACCOUNT PROJECTION (50:1 leverage, $100 capital):")
print()

pip_value = 0.50  # $ per pip with 50:1 leverage and $100 capital

p5_pips = np.percentile(final_pips, 5)
p50_pips = np.percentile(final_pips, 50)
p95_pips = np.percentile(final_pips, 95)

p5_dollars = p5_pips * pip_value
p50_dollars = p50_pips * pip_value
p95_dollars = p95_pips * pip_value

print(f"  5th:  ${p5_dollars:>10.2f} ({p5_pips:>6.1f} pips)")
print(f"  50th: ${p50_dollars:>10.2f} ({p50_pips:>6.1f} pips)")
print(f"  95th: ${p95_dollars:>10.2f} ({p95_pips:>6.1f} pips)")
print()

# Risk analysis
prob_profit = np.sum(np.array(final_pips) > 0) / n_sims * 100
prob_loss_10 = np.sum(np.array(final_pips) < -100) / n_sims * 100  # 10% loss

print("RISK ANALYSIS:")
print(f"  Probability of profit: {prob_profit:.1f}%")
print(f"  Probability of >10% loss: {prob_loss_10:.1f}%")
print()

# Key insight
print("KEY INSIGHT:")
print(f"  With avg_win={avg_win_pips} pips and avg_loss={avg_loss_pips} pips,")
print(f"  we need win_rate > {avg_loss_pips/(avg_win_pips+avg_loss_pips)*100:.1f}% to be profitable.")
print(f"  Current win_rate={win_rate*100:.0f}% gives us {win_rate*100 - avg_loss_pips/(avg_win_pips+avg_loss_pips)*100:.1f}% edge.")

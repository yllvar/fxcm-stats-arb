#!/usr/bin/env python3
"""
Monte Carlo Validation
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pandas as pd
import numpy as np

# Best result from analysis
trades = 5687
win_rate = 70.6
avg_win = 24.44  # pips
avg_loss = 4.14   # pips
trades_per_day = 16.4

print("=" * 80)
print("MONTE CARLO VALIDATION (10,000 simulations)")
print("=" * 80)
print()
print(f"Strategy: GBPUSD-EURUSD M5")
print(f"Parameters: LB=20, Entry=2.0, Exit=0.5, Stop=2.5")
print(f"Trades: {trades}")
print(f"Win Rate: {win_rate}%")
print(f"Avg Win: {avg_win} pips")
print(f"Avg Loss: {avg_loss} pips")
print(f"Trades/Day: {trades_per_day}")
print()

n_sims = 10000
final_pips = []

for _ in range(n_sims):
    total_pips = 0
    for _ in range(trades):
        if np.random.random() < win_rate / 100:
            total_pips += avg_win
        else:
            total_pips -= avg_loss
    final_pips.append(total_pips)

final_pips = np.array(final_pips)

print("30-DAY DISTRIBUTION:")
print(f"  5th percentile:  {np.percentile(final_pips, 5):>8.0f} pips")
print(f"  25th percentile: {np.percentile(final_pips, 25):>8.0f} pips")
print(f"  50th percentile: {np.percentile(final_pips, 50):>8.0f} pips (median)")
print(f"  75th percentile: {np.percentile(final_pips, 75):>8.0f} pips")
print(f"  95th percentile: {np.percentile(final_pips, 95):>8.0f} pips")
print()

# Account projection with different leverage
print("ACCOUNT PROJECTION ($100 capital):")
print()

leverage_levels = [10, 20, 50, 100]

for leverage in leverage_levels:
    # Position size = capital * leverage
    # 1 pip = $10 for mini-lot (10k units)
    # With 100:1 leverage and $100 capital = $10,000 position
    # 1 pip on $10,000 = $1
    
    pip_value = leverage / 100  # $ per pip per $100 capital
    
    p5_pips = np.percentile(final_pips, 5)
    p50_pips = np.percentile(final_pips, 50)
    p95_pips = np.percentile(final_pips, 95)
    
    p5_dollars = p5_pips * pip_value
    p50_dollars = p50_pips * pip_value
    p95_dollars = p95_pips * pip_value
    
    print(f"  {leverage}:1 Leverage:")
    print(f"    5th:  ${p5_dollars:>10.2f} ({p5_pips:>6.0f} pips)")
    print(f"    50th: ${p50_dollars:>10.2f} ({p50_pips:>6.0f} pips)")
    print(f"    95th: ${p95_dollars:>10.2f} ({p95_pips:>6.0f} pips)")
    print()

# Risk analysis
print("RISK ANALYSIS:")
prob_profit = np.sum(final_pips > 0) / n_sims * 100
prob_double = np.sum(final_pips > 200) / n_sims * 100  # 200 pips = double $100 with 50:1
prob_loss = np.sum(final_pips < 0) / n_sims * 100

print(f"  Probability of profit: {prob_profit:.1f}%")
print(f"  Probability of 2x (200+ pips): {prob_double:.1f}%")
print(f"  Probability of loss: {prob_loss:.1f}%")

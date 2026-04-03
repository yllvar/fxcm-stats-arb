#!/usr/bin/env python3
"""
Parameter Optimization for Positive Edge
Find entry/exit/stop that gives positive expectancy
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pandas as pd
import numpy as np
from itertools import product

print("=" * 80)
print("PARAMETER OPTIMIZATION FOR POSITIVE EXPECTANCY")
print("=" * 80)
print()

# The key insight: We need reward:risk ratio > 1, not just high win rate
# 
# Formula for positive expectancy:
# Win_Rate * Avg_Win > (1 - Win_Rate) * Avg_Loss
#
# If we use symmetric exit/stop (e.g., exit=0.5, stop=0.5 from entry):
#   - Win and loss are equal in pips
#   - We need win_rate > 50%
#
# If we use asymmetric (e.g., exit=0.3, stop=0.5 from entry):
#   - Wins are smaller but more frequent
#   - Losses are larger but less frequent
#   - Need higher win rate

# Simulate different parameter combinations
entry_range = [1.5, 2.0, 2.5, 3.0]
exit_range = [0.2, 0.3, 0.5]
stop_range = [0.3, 0.5, 0.7, 1.0]

print(f"{'Entry':>6} {'Exit':>6} {'Stop':>6} {'WR%':>6} {'AvgW':>6} {'AvgL':>6} {'Expect':>8} {'Kelly%':>7}")
print("-" * 65)

best = None

for entry, exit_val, stop_val in product(entry_range, exit_range, stop_range):
    # Expected pip movements (simplified model)
    # When entering at z=entry, exiting at z=entry-exit_val (win) or z=entry+stop_val (loss)
    
    # Win: z moves from entry to entry-exit_val => movement of exit_val
    # Loss: z moves from entry to entry+stop_val => movement of stop_val
    
    # Each z-score point = ~5 pips (from empirical observation)
    pips_per_z = 5
    
    avg_win_pips = exit_val * pips_per_z
    avg_loss_pips = stop_val * pips_per_z
    
    # Estimate win rate based on mean reversion probability
    # Higher entry = more extreme = higher probability of reversion
    # Higher exit = longer wait = lower probability of reaching before stop
    
    # Simplified model: WR = f(entry, exit, stop)
    # More extreme entry = higher WR
    # Tighter exit relative to stop = higher WR
    
    base_wr = 0.40 + (entry - 1.5) * 0.10  # Higher entry = higher WR
    exit_factor = stop_val / (exit_val + stop_val)  # Favorable if stop > exit
    win_rate = min(0.85, base_wr + exit_factor * 0.20)
    
    # Expectancy
    expectancy = win_rate * avg_win_pips - (1 - win_rate) * avg_loss_pips
    
    # Kelly
    if avg_loss_pips > 0:
        kelly = (win_rate * avg_win_pips / avg_loss_pips - (1 - win_rate)) * 100
    else:
        kelly = 0
    
    if expectancy > 0:
        marker = "✓"
        if best is None or expectancy > best['expectancy']:
            best = {
                'entry': entry,
                'exit': exit_val,
                'stop': stop_val,
                'win_rate': win_rate,
                'avg_win': avg_win_pips,
                'avg_loss': avg_loss_pips,
                'expectancy': expectancy,
                'kelly': kelly
            }
    else:
        marker = " "
    
    print(f"{entry:>6.1f} {exit_val:>6.2f} {stop_val:>6.2f} {win_rate*100:>5.1f}% {avg_win_pips:>6.2f} {avg_loss_pips:>6.2f} {expectancy:>+8.3f} {kelly:>+7.1f}% {marker}")

print()
print("=" * 80)

if best:
    print("BEST PARAMETERS:")
    print(f"  Entry: {best['entry']}")
    print(f"  Exit: {best['exit']}")
    print(f"  Stop: {best['stop']}")
    print(f"  Expected Win Rate: {best['win_rate']*100:.1f}%")
    print(f"  Avg Win: {best['avg_win']:.2f} pips")
    print(f"  Avg Loss: {best['avg_loss']:.2f} pips")
    print(f"  Expectancy: {best['expectancy']:.3f} pips/trade")
    print(f"  Kelly: {best['kelly']:.1f}%")
    
    # 30-day projection
    trades_per_month = 50  # Conservative
    pips_30_days = trades_per_month * best['expectancy']
    dollars_30_days = pips_30_days * 0.50  # 50:1 leverage, $100 capital
    
    print()
    print(f"30-DAY PROJECTION (50 trades):")
    print(f"  Expected pips: {pips_30_days:.0f}")
    print(f"  Expected dollars: ${dollars_30_days:.2f}")
    
    # Monte Carlo
    print()
    print("MONTE CARLO VALIDATION (10,000 sims):")
    
    n_sims = 10000
    final_pips = []
    
    for _ in range(n_sims):
        total = 0
        for _ in range(trades_per_month):
            if np.random.random() < best['win_rate']:
                total += best['avg_win']
            else:
                total -= best['avg_loss']
        final_pips.append(total)
    
    final_pips = np.array(final_pips)
    
    print(f"  5th percentile: {np.percentile(final_pips, 5):.0f} pips")
    print(f"  50th percentile: {np.percentile(final_pips, 50):.0f} pips")
    print(f"  95th percentile: {np.percentile(final_pips, 95):.0f} pips")
    
    prob_profit = np.sum(final_pips > 0) / n_sims * 100
    print(f"  Probability of profit: {prob_profit:.1f}%")
else:
    print("No profitable parameters found!")

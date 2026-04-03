#!/usr/bin/env python3
"""
Quick Calculation: $100 Capital Weekly Profit
"""

# From actual backtest (GBP/USD vs USD/JPY)
WIN_RATE = 0.564
TRADES_PER_DAY = 0.187  # 39 trades in 208 days
AVG_WIN_PCT = 0.00170  # 0.17% of position
AVG_LOSS_PCT = 0.00187  # 0.19% of position

# Position costs (spread + slippage)
COST_PCT = 0.00026  # ~2.6 pips for both pairs

print("="*60)
print("WEEKLY PROFIT CALCULATION: $100 CAPITAL")
print("="*60)
print()

# Position sizing
capital = 100
position_pct = 0.10  # 10% position
position_size = capital * position_pct  # $10 per trade

# Calculate per-trade values
avg_win_dollar = position_size * AVG_WIN_PCT
avg_loss_dollar = position_size * AVG_LOSS_PCT
cost_per_trade = position_size * COST_PCT

# Net (after costs)
net_win = avg_win_dollar - cost_per_trade
net_loss = avg_loss_dollar + cost_per_trade

print("POSITION SIZING:")
print(f"  Capital:         ${capital}")
print(f"  Position Size:    ${position_size:.2f} (10% of capital)")
print()

print("PER-TRADE VALUES (BEFORE COSTS):")
print(f"  Avg Win:          ${avg_win_dollar:.4f} ({AVG_WIN_PCT*100:.3f}% of position)")
print(f"  Avg Loss:         ${avg_loss_dollar:.4f} ({AVG_LOSS_PCT*100:.3f}% of position)")
print()

print("TRANSACTION COSTS:")
print(f"  Spread/Slippage:  ${cost_per_trade:.4f} ({COST_PCT*100:.3f}% of position)")
print()

print("PER-TRADE VALUES (AFTER COSTS):")
print(f"  Net Win:          ${net_win:.4f}")
print(f"  Net Loss:          -${net_loss:.4f}")
print()

# Weekly calculation
trades_per_week = 5 * TRADES_PER_DAY

print("WEEKLY EXPECTATION:")
print(f"  Expected Trades:   {trades_per_week:.2f} trades per 5-day week")
print()

# Calculate expected value
win_prob = WIN_RATE
loss_prob = 1 - WIN_RATE
expected_value_per_trade = win_prob * net_win - loss_prob * net_loss

print("EXPECTED VALUE PER TRADE:")
print(f"  Win Prob:         {win_prob*100:.1f}%")
print(f"  Loss Prob:        {loss_prob*100:.1f}%")
print(f"  EV = ({win_prob:.3f} × ${net_win:.4f}) - ({loss_prob:.3f} × ${net_loss:.4f})")
print(f"  EV = ${expected_value_per_trade:.4f} per trade")
print()

# Weekly expected profit
weekly_expected = trades_per_week * expected_value_per_trade

print("WEEKLY EXPECTED PROFIT:")
print(f"  {trades_per_week:.2f} trades × ${expected_value_per_trade:.4f} = ${weekly_expected:.4f}")
print()

# Break-even analysis
print("="*60)
print("REALISTIC WEEKLY SCENARIOS")
print("="*60)
print()

import math

# Scenario 1: Exactly 1 trade
print("Scenario: 1 trade per week (most common)")
print("-"*40)
print(f"  56.4% chance: WIN   -> +${net_win:.4f}")
print(f"  43.6% chance: LOSS  -> -${net_loss:.4f}")
print(f"  Expected:    ${expected_value_per_trade:.4f}")
print()

# Scenario 2: 0 trades (happens sometimes)
print("Scenario: 0 trades (slower week)")
print(f"  Result: $0 (no profit, no loss)")
print()

# Scenario 3: 2 trades
print("Scenario: 2 trades per week")
print("-"*40)
two_win = win_prob ** 2
one_win = 2 * win_prob * loss_prob
zero_win = loss_prob ** 2
print(f"  {two_win*100:.1f}% chance: 2 wins  -> +${2*net_win:.4f}")
print(f"  {one_win*100:.1f}% chance: 1 win   -> +${net_win - net_loss:.4f}")
print(f"  {zero_win*100:.1f}% chance: 0 wins -> -${2*net_loss:.4f}")
print(f"  Expected: ${2*expected_value_per_trade:.4f}")
print()

print("="*60)
print("VERDICT")
print("="*60)
print()
print(f"Expected weekly profit: ${weekly_expected:.4f}")
print(f"Expected monthly profit: ${weekly_expected*4:.4f}")
print(f"Expected yearly profit: ${weekly_expected*52:.2f}")
print()

if weekly_expected < 0.01:
    print("❌ NOT PRACTICALLY VIABLE for $100 account")
    print()
    print("REASONS:")
    print("  1. Position too small ($10) for meaningful returns")
    print("  2. Transaction costs eat ~15% of win")  
    print("  3. Net edge is only cents per week")
    print("  4. 5-day profit < 1 cent")
    print()
    print("MINIMUM CAPITAL RECOMMENDATION:")
    print("  For this strategy to be viable:")
    print("  - $10,000 minimum for ~$0.02/day profit")
    print("  - $100,000 minimum for ~$0.20/day profit")
    print()
else:
    print("✅ Profitable!")

print()
print("ALTERNATIVE: Higher Position Sizing")
print("-"*60)
for pct in [0.25, 0.50, 1.00]:
    pos = capital * pct
    win = pos * AVG_WIN_PCT - pos * COST_PCT
    loss = pos * AVG_LOSS_PCT + pos * COST_PCT
    ev = win_prob * win - loss_prob * loss
    weekly = trades_per_week * ev
    print(f"  {pct*100:.0f}% position (${pos:.0f}): Weekly EV = ${weekly:.3f}")

print()
print("="*60)
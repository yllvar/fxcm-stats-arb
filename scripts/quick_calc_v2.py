#!/usr/bin/env python3
"""
Correct Weekly Profit Calculation: $100 Capital

Using NET per-trade values from actual backtest (costs already deducted).
"""

# FROM ACTUAL BACKTEST (GBP/USD vs USD/JPY)
# 39 trades on $10,000 capital with 10% position ($1,000 position)
# Net avg win: $1.702, Net avg loss: $1.871 (these are AFTER costs)

# Per-trade values from backtest
WIN_RATE = 0.564
BACKTEST_CAPITAL = 10000
BACKTEST_POSITION_SIZE = 0.10  # 10%
BACKTEST_POSITION_DOLLAR = BACKTEST_CAPITAL * BACKTEST_POSITION_SIZE  # $1,000

# Gross win/loss percentages (from spread analysis)
GROSS_WIN_PCT = 0.00170  # 0.17% of position
GROSS_LOSS_PCT = 0.00187  # 0.19% of position

# Cost per round trip
COST_PCT = 0.00026  # 2.6 pips

print("="*60)
print("WEEKLY PROFIT: $100 CAPITAL (CORRECTED)")
print("="*60)
print()

# For $100capital
capital = 100
position_pct = 0.10
position_size = capital * position_pct  # $10

# Scale backtest results to $100 capital
# Backtest: $1,702 win on $1000 position = $0.017 win on $10 position
avg_win = 1.702 * (position_size / BACKTEST_POSITION_DOLLAR)  # $0.017
avg_loss = 1.871 * (position_size / BACKTEST_POSITION_DOLLAR)  # $0.019

# These are NET values (after costs) from backtest
# But let's verify by calculating from gross
gross_win = position_size * GROSS_WIN_PCT  # $0.0170
gross_loss = position_size * GROSS_LOSS_PCT  # $0.0187
cost = position_size * COST_PCT  # $0.0026

net_win_corrected = gross_win - cost  # Should be ~$0.0144
net_loss_corrected = gross_loss + cost  # Should be ~$0.0213

print("POSITION SIZING:")
print(f"  Capital:          ${capital}")
print(f"  Position Size:     ${position_size:.2f} (10%)")
print()

print("PER-TRADE BREAKDOWN:")
print(f"  Gross Win:        ${gross_win:.4f}")
print(f"  Gross Loss:       -${gross_loss:.4f}")
print(f"  Cost (spread):     -${cost:.4f}")
print()
print(f"  NET Win:          +${net_win_corrected:.4f}")
print(f"  NET Loss:          -${net_loss_corrected:.4f}")
print()

# Expected value
win_prob = WIN_RATE
loss_prob = 1 - WIN_RATE
ev_per_trade = win_prob * net_win_corrected - loss_prob * net_loss_corrected

print("EXPECTED VALUE PER TRADE:")
print(f"  Win:              {win_prob*100:.1f}% × ${net_win_corrected:.4f} = ${win_prob * net_win_corrected:.4f}")
print(f"  Loss:             {loss_prob*100:.1f}% × ${net_loss_corrected:.4f} = ${loss_prob * net_loss_corrected:.4f}")
print(f"  NET EV:           ${ev_per_trade:.5f} per trade")
print()

# Weekly expectation
trades_per_day = 39 / 208  # From backtest: 39 trades in 208 days
trades_per_week = trades_per_day * 5

print("WEEKLY EXPECTATION:")
print(f"  Trades/day:       {trades_per_day:.3f}")
print(f"  Trades/week:      {trades_per_week:.2f}")
print(f"  Weekly EV:        {trades_per_week:.2f} × ${ev_per_trade:.5f} = ${trades_per_week * ev_per_trade:.4f}")
print()

# Profit factor check
profit_factor = (win_prob * net_win_corrected) / (loss_prob * net_loss_corrected)
print(f"  Profit Factor:    {profit_factor:.3f}")
print()

if ev_per_trade > 0:
    print("✅ STRATEGY IS PROFITABLE")
else:
    print("❌ STRATEGY IS NOT PROFITABLE")

print()
print("="*60)
print("5-DAY WEEK SCENARIOS")
print("="*60)
print()

import math

for num_trades in [0, 1, 2, 3]:
    if num_trades == 0:
        prob = math.exp(-trades_per_week)  # Poisson probability of0 trades
        print(f"{num_trades} trades: {prob*100:.1f}% chance -> $0 (no trades)")
    else:
        # Calculate P&L distribution
        best_case = num_trades * net_win_corrected
        worst_case = -num_trades * net_loss_corrected
        expected = num_trades * ev_per_trade
        
        # Probability of exactly k wins out of n trades
        results = []
        for k in range(num_trades + 1):
            # k wins, (n-k) losses
            prob_k = math.comb(num_trades, k) * (win_prob ** k) * (loss_prob ** (num_trades - k))
            pnl = k * net_win_corrected - (num_trades - k) * net_loss_corrected
            results.append((k, prob_k, pnl))
        
        print(f"{num_trades} trades:")
        print(f"  Best case (all win):    +${best_case:.4f}")
        print(f"  Worst case (all loss):  -${abs(worst_case):.4f}")
        print(f"  Expected:             ${expected:.4f}")
        print(f"  Distribution:")
        for k, prob, pnl in results:
            print(f"    {k}W/{num_trades-k}L: {prob*100:.1f}% -> ${pnl:+.4f}")
        print()

print("="*60)
print("ANSWER TO YOUR QUESTION")
print("="*60)
print()
print(f"With $100 capital and 10% position sizing:")
print(f"  Expected trades per week:     ~{trades_per_week:.1f}")
print(f"  Expected profit per week:     ${trades_per_week * ev_per_trade:.4f}")
print(f"  Expected profit per month:     ${trades_per_week * ev_per_trade *4:.4f}")
print(f"  Expected profit per year:       ${trades_per_week * ev_per_trade * 52:.2f}")
print()
if trades_per_week * ev_per_trade > 0:
    print("✅ YES, THE STRATEGY IS PROFITABLE")
    print(f"   But expected profit is only ${trades_per_week * ev_per_trade:.4f} per week")
    print(f"   That's less than 1 cent per week on $100.")
else:
    print("❌ NO, THE STRATEGY IS NOT PROFITABLE at this capital level")
print()
print("To make meaningful profits:")
print(f"  $10,000 capital -> ~${trades_per_week * ev_per_trade * (10000/100):.2f}/month")
print(f"  $100,000 capital -> ~${trades_per_week * ev_per_trade * (100000/100):.0f}/month")
print()
print("="*60)
#!/usr/bin/env python3
"""
FINAL ANSWER: Weekly Profit with $100 Capital

Using ACTUAL backtest results from production_check.py
"""

# FROM BACKTEST (GBP/USD vs USD/JPY):
# - Total Trades: 39
# - Win Rate: 56.4%
# - Profit Factor: 1.18
# - Net Profit: $5.63
# - Capital: $10,000
# - Position Size: 10% = $1,000

TOTAL_TRADES = 39
WIN_RATE = 0.564
PROFIT_FACTOR = 1.18
NET_PROFIT = 5.63
BACKTEST_CAPITAL = 10000
BACKTEST_POSITION = 0.10  # $1,000

# Calculate per-trade values from backtest
num_wins = int(TOTAL_TRADES * WIN_RATE)  # 22
num_losses = TOTAL_TRADES - num_wins  # 17

# From profit factor = Gross Profit / Gross Loss
# And Net Profit = Gross Profit - Gross Loss
# Let Gross Loss = L, Gross Profit = 1.18L
# Net Profit = 1.18L - L = 0.18L = 5.63
# So L = 31.27, Gross Profit = 36.90

gross_loss = NET_PROFIT / (PROFIT_FACTOR - 1)  # = 31.27
gross_profit = PROFIT_FACTOR * gross_loss  # = 36.90

avg_win = gross_profit / num_wins  # = $1.68
avg_loss = gross_loss / num_losses  # = $1.84

print("="*70)
print("STRATEGY PROFITABILITY CALCULATION (FROM ACTUAL BACKTEST)")
print("="*70)
print()

print("BACKTEST RESULTS:")
print(f"  Total Trades:      {TOTAL_TRADES}")
print(f"  Wins:              {num_wins} ({WIN_RATE*100:.1f}%)")
print(f"  Losses:            {num_losses} ({(1-WIN_RATE)*100:.1f}%)")
print(f"  Profit Factor:     {PROFIT_FACTOR:.2f}")
print(f"  Net Profit:         ${NET_PROFIT:.2f}")
print()

print("PER-TRADE VALUES:")
print(f"  Avg Win:           ${avg_win:.4f}")
print(f"  Avg Loss:          ${avg_loss:.4f}")
print()

# Expected value per trade
ev_per_trade = (WIN_RATE * avg_win) - ((1 - WIN_RATE) * avg_loss)
print(f"Expected Value per Trade: ${ev_per_trade:.5f}")
print()

# Weekly projection for $100 capital
print("="*70)
print("WEEKLY PROFIT: $100 CAPITAL")
print("="*70)
print()

capital_100 = 100
position_100 = 0.10  # 10% = $10

# Scale EV to $100 capital (linear scaling)
scaling_factor = (capital_100 * position_100) / (BACKTEST_CAPITAL * BACKTEST_POSITION)
ev_100 = ev_per_trade * scaling_factor

print(f"Scaling from backtest:")
print(f"  Backtest: ${BACKTEST_CAPITAL} capital, {BACKTEST_POSITION*100:.0f}% position = ${BACKTEST_CAPITAL * BACKTEST_POSITION}")
print(f"  Your account: ${capital_100} capital, {position_100*100:.0f}% position = ${capital_100 * position_100}")
print(f"  Scaling factor: {scaling_factor:.4f}")
print()

# Trade frequency
trades_per_bar = TOTAL_TRADES / 5000  # 39 trades in 5000 bars
bars_per_day = 24  # H1 timeframe
trades_per_day = trades_per_bar * bars_per_day
trades_per_week = trades_per_day * 5

print("TRADE FREQUENCY:")
print(f"  Trades per day:     {trades_per_day:.3f}")
print(f"  Trades per week:    {trades_per_week:.2f}")
print()

# Weekly expectation
weekly_ev = trades_per_week * ev_100

print("WEEKLY EXPECTATION:")
print(f"  Expected trades:    {trades_per_week:.2f}")
print(f"  EV per trade:       ${ev_100:.5f}")
print(f"  Weekly EV:         ${weekly_ev:.4f}")
print()

# Answer the question
print("="*70)
print("ANSWER")
print("="*70)
print()

if weekly_ev > 0:
    print(f"✅ YES, THE STRATEGY IS PROFITABLE")
    print()
    print(f"With $100 capital and 10% position sizing:")
    print(f"  Expected profit per week:   ${weekly_ev:.3f}")
    print(f"  Expected profit per month:  ${weekly_ev *4:.3f}")
    print(f"  Expected profit per year:   ${weekly_ev *52:.2f}")
    print()
    if weekly_ev < 0.01:
        print("⚠️  But the profit is tiny (less than 1 cent per week)")
        print("   This is due to small capital and low trade frequency.")
        print()
        print("TO MAKE MEANINGFUL PROFITS:")
        print(f"  $10,000 capital → ${weekly_ev * 100:.2f}/month")
        print(f"  $100,000 capital → ${weekly_ev * 1000:.0f}/month")
else:
    print(f"❌ NO, THE STRATEGY IS NOT PROFITABLE at this level")
    print(f"  Expected loss per week: ${abs(weekly_ev):.3f}")

print()
print("="*70)
print("IMPORTANT NOTES")
print("="*70)
print()
print("1. This is the REALISTIC expected value based on actual backtest data.")
print()
print("2. Profit Factor 1.18 means the strategy HAS a positive edge.")
print()
print("3. The edge is small: ~$0.14 per trade on $1000 position.")
print()
print("4. With $100 capital (10% position = $10), edge is ~$0.0014 per trade.")
print()
print("5. Trade frequency is LOW: ~1 trade per week on average.")
print()
print("6. Result: Positive but tiny profits for $100 account.")
print("="*70)
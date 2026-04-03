#!/usr/bin/env python3
"""
Clean 30-Day Compounding Projection: 100:1 Leverage
Shows exponential growth with consistent compounding
"""

import numpy as np

# Strategy Parameters
WIN_RATE = 0.564
AVG_WIN_PCT = 0.00170  # 0.17%
AVG_LOSS_PCT = 0.00187  # 0.19%
LEVERAGE = 100
INITIAL_CAPITAL = 100

print("="*85)
print("30-DAY COMPOUNDING PROJECTION: 100:1 LEVERAGE ON $100")
print("="*85)
print()
print("STRATEGY:")
print(f"  Win Rate:       {WIN_RATE*100:.1f}%")
print(f"  Avg Win:       {AVG_WIN_PCT*100:.3f}% of position")
print(f"  Avg Loss:       {AVG_LOSS_PCT*100:.3f}% of position")
print(f"  Leverage:       {LEVERAGE}:1")
print()

# Run many simulations to get expected values
np.random.seed(42)
NUM_SIMS = 5000

# With ~0.19 trades/day = ~5.7 trades/30 days
# For cleaner projection, let's use 6 trades over 30 days

TRADES_30_DAYS = 6

print("="*85)
print("MONTE CARLO SIMULATION (5000 runs, 6 trades)")
print("="*85)
print()

sims = []
for _ in range(NUM_SIMS):
    capital = INITIAL_CAPITAL
    for _ in range(TRADES_30_DAYS):
        position = capital * LEVERAGE
        if np.random.random() < WIN_RATE:
            capital += position * AVG_WIN_PCT
        else:
            capital -= position * AVG_LOSS_PCT
    sims.append(capital)

sims = np.array(sims)
returns = (sims - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100

print(f"{'Percentile':<18} {'Final Capital':<15} {'Return':<15} {'Interpretation'}")
print("-"*65)
print(f"{'5th (Very Unlucky)':<18} ${np.percentile(sims, 5):<13,.2f} {np.percentile(returns, 5):>+13.1f}%   Capital decimated")
print(f"{'25th (Unlucky)':<18} ${np.percentile(sims, 25):<13,.2f} {np.percentile(returns, 25):>+13.1f}%   Significant loss")
print(f"{'50th (Median)':<18} ${np.percentile(sims, 50):<13,.2f} {np.percentile(returns, 50):>+13.1f}%   Expected outcome")
print(f"{'75th (Lucky)':<18} ${np.percentile(sims, 75):<13,.2f} {np.percentile(returns, 75):>+13.1f}%   Good profit")
print(f"{'95th (Very Lucky)':<18} ${np.percentile(sims, 95):<13,.2f} {np.percentile(returns, 95):>+13.1f}%   Excellent")
print()

# Run one specific path for detailed table
np.random.seed(123)
capital = INITIAL_CAPITAL
path = [(0, INITIAL_CAPITAL, INITIAL_CAPITAL * LEVERAGE)]

print("="*85)
print("EXAMPLE PATH: TRADE-BY-TRADE CAPITAL GROWTH")
print("="*85)
print()
print(f"{'Trade':<6} {'Win/Loss':<10} {'Position':<12} {'P&L':<12} {'Capital':<12} {'Return':<10}")
print("-"*65)

for i in range(TRADES_30_DAYS):
    position = capital * LEVERAGE
    is_win = np.random.random() < WIN_RATE
    
    if is_win:
        pnl = position * AVG_WIN_PCT
        result = "WIN"
    else:
        pnl = -position * AVG_LOSS_PCT
        result = "LOSS"
    
    capital += pnl
    ret = (capital - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    print(f"{i+1:<6} {result:<10} ${position:<11,.0f} ${pnl:<+11,.2f} ${capital:<11,.2f} {ret:>+8.1f}%")
    path.append((i+1, capital, position))

print()
print("="*85)
print("30-DAY PROGRESSION TABLE")
print("="*85)
print()

# Create day-by-day table (assuming ~0.19 trades/day = 1 trade per 5 days)
print(f"{'Day':<5} {'Event':<20} {'Position':<12} {'Capital':<12} {'Return':<10}")
print("-"*60)

# Start
print(f"{'0':<5} {'START':<20} ${path[0][2]:<11,.0f} ${path[0][1]:<11,.2f} {'0.0%':<10}")

# After each trade
for trade_num, cap, pos in path[1:]:
    day = int(trade_num * 5)  # Approximate day
    ret = (cap - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    print(f"{day:<5} {'After Trade ' + str(trade_num):<20} ${pos:<11,.0f} ${cap:<11,.2f} {ret:>+8.1f}%")

# Fill remaining days (no trades)
last_cap = path[-1][1]
last_pos = path[-1][2]
for day in range(int(path[-1][0] * 5) + 1, 31):
    ret = (last_cap - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    print(f"{day:<5} {'(no trade)':<20} ${last_pos:<11,.0f} ${last_cap:<11,.2f} {ret:>+8.1f}%")

print()
print("="*85)
print("PROJECTED GROWTH OVER TIME")
print("="*85)
print()

# Project longer timeframes
print(f"{'Period':<12} {'Trades':<8} {'Expected Final':<18} {'Expected Return':<15}")
print("-"*55)

for period, trades in [("7 Days", 2), ("14 Days", 4), ("30 Days", 6), 
                       ("60 Days", 12), ("90 Days", 17), ("180 Days", 34)]:
    # Run simulations
    sim_results = []
    for _ in range(1000):
        cap = INITIAL_CAPITAL
        for _ in range(trades):
            pos = cap * LEVERAGE
            if np.random.random() < WIN_RATE:
                cap += pos * AVG_WIN_PCT
            else:
                cap -= pos * AVG_LOSS_PCT
        sim_results.append(cap)
    
    median = np.median(sim_results)
    median_ret = (median - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    print(f"{period:<12} {trades:<8} ${median:<16,.2f} {median_ret:>+13.1f}%")

print()
print("="*85)
print("COMPOUNDING EFFECT VISUALIZATION")
print("="*85)
print()

# Show how position grows
final_capital = path[-1][1]
position_growth = (final_capital / INITIAL_CAPITAL - 1) * 100

print(f"Starting Position: ${INITIAL_CAPITAL * LEVERAGE:,.0f}")
print(f"Ending Position:   ${final_capital * LEVERAGE:,.0f}")
print(f"Position Growth:   {position_growth:+.1f}%")
print()
print(f"Starting P&L per trade: ${INITIAL_CAPITAL * LEVERAGE * AVG_WIN_PCT:,.2f} (win)")
print(f"Ending P&L per trade:   ${final_capital * LEVERAGE * AVG_WIN_PCT:,.2f} (win)")
print(f"P&L Increase:          {((final_capital / INITIAL_CAPITAL) - 1) * 100:+.1f}%")
print()
print("Each winning trade earns MORE as capital compounds!")
print()

print("="*85)
print("SUMMARY")
print("="*85)
print()
print(f"With 100:1 leverage on $100:")
print()
print(f"  • Position Size:           $10,000")
print(f"  • 30-Day Median Return:    +{np.percentile(returns, 50):.1f}%")
print(f"  • 30-Day Best Case (95th): +{np.percentile(returns, 95):.1f}%")
print(f"  • 30-Day Worst Case (5th): {np.percentile(returns, 5):.1f}%")
print()
print(f"  • Compounding amplifies wins (larger positions)")
print(f"  • But also amplifies losses")
print(f"  • Variance is HIGH with only 6 trades")
print()
print(f"KEY INSIGHT:")
print(f"  With 100:1 leverage, even with positive edge:")
print(f"  - Small capital = small absolute profits")
print(f"  - High variance = unpredictable outcomes")
print(f"  - Compounding works, but slowly")
print()
print("="*85)
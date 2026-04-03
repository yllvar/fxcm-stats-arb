#!/usr/bin/env python3
"""
30-Day Compounding Projection: 100:1 Leverage
$100 Capital - Multiple Simulations to Show Expected vs Lucky Paths

Shows trade-by-trade compounding with exponential growth.
"""

import numpy as np
from datetime import datetime

# Strategy Parameters (from actual backtest)
WIN_RATE = 0.564
AVG_WIN_PCT = 0.00170  # 0.17% of position
AVG_LOSS_PCT = 0.00187  # 0.19% of position
TRADES_PER_DAY = 0.187  # ~39 trades in 208 days
LEVERAGE = 100
INITIAL_CAPITAL = 100

def simulate_trades(capital, num_trades, leverage):
    """Simulate trades with compounding"""
    trades = []
    for _ in range(num_trades):
        position = capital * leverage
        is_win = np.random.random() < WIN_RATE
        
        if is_win:
            pnl = position * AVG_WIN_PCT
        else:
            pnl = -position * AVG_LOSS_PCT
        
        capital += pnl
        trades.append({'capital': capital, 'pnl': pnl, 'is_win': is_win})
    
    return trades, capital

# Run multiple simulations to get statistics
NUM_SIMS = 1000
np.random.seed(42)

num_trades_30 = int(30 * TRADES_PER_DAY)
all_final_capitals = []

print("="*90)
print("30-DAY COMPOUNDING PROJECTION: 100:1 LEVERAGE")
print("="*90)
print()
print("STRATEGY PARAMETERS:")
print(f"  Starting Capital:      ${INITIAL_CAPITAL}")
print(f"  Leverage:             {LEVERAGE}:1")
print(f"  Position Size:        ${INITIAL_CAPITAL * LEVERAGE:,.0f}")
print(f"  Win Rate:             {WIN_RATE*100:.1f}%")
print(f"  Avg Win:             {AVG_WIN_PCT*100:.3f}% of position")
print(f"  Avg Loss:             {AVG_LOSS_PCT*100:.3f}% of position")
print(f"  Trades/30 Days:       {num_trades_30}")
print()

print("Running 1000 simulations to find expected path...")
sim_results = []
for _ in range(NUM_SIMS):
    trades, final = simulate_trades(INITIAL_CAPITAL, num_trades_30, LEVERAGE)
    sim_results.append({'final': final, 'trades': trades})

# Get median and lucky paths
sorted_results = sorted(sim_results, key=lambda x: x['final'])
median_result = sorted_results[NUM_SIMS // 2]
lucky_result = sorted_results[int(NUM_SIMS * 0.9)]  # 90th percentile
unlucky_result = sorted_results[int(NUM_SIMS * 0.1)]  # 10th percentile

print()
print("="*90)
print("MONTE CARLO RESULTS (1000 simulations)")
print("="*90)
print()

# Calculate statistics
final_capitals = [r['final'] for r in sim_results]
returns = [(f - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100 for f in final_capitals]

print(f"{'Percentile':<15} {'Final Capital':<15} {'Return %':<15} {'Status'}")
print("-"*60)
print(f"{'10th (Unlucky)':<15} ${unlucky_result['final']:<13,.2f} {returns[int(NUM_SIMS*0.1)]:>+13.1f}%")
print(f"{'50th (Median)':<15} ${median_result['final']:<13,.2f} {returns[NUM_SIMS//2]:>+13.1f}%")
print(f"{'90th (Lucky)':<15} ${lucky_result['final']:<13,.2f} {returns[int(NUM_SIMS*0.9)]:>+13.1f}%")
print()

# Show median path trade-by-trade
print("="*90)
print("MEDIAN PATH: TRADE-BY-TRADE CAPITAL PROGRESSION")
print("="*90)
print()

median_trades = median_result['trades']
print(f"{'Trade':<6} {'Capital':<12} {'Position':<12} {'Daily P&L':<12} {'Running Return':<15}")
print("-"*60)

for i, trade in enumerate(median_trades):
    position = trade['capital'] * LEVERAGE
    pnl = trade['pnl']
    capital = trade['capital']
    ret = (capital - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    
    print(f"{i+1:<6} ${capital:<11,.2f} ${position:<11,.0f} ${pnl:<+11,.4f} {ret:>+13.2f}%")

print()
print("="*90)
print("30-DAY COMPOUNDING TABLE (MEDIAN PATH)")
print("="*90)
print()

# Group by day
print(f"{'Day':<4} {'Trades':<7} {'Position':<12} {'Daily P&L':<12} {'Capital':<12} {'Return':<10}")
print("-"*60)

current_capital = INITIAL_CAPITAL
trade_idx = 0
for day in range(1, 31):
    day_pnl = 0
    day_trades = 0
    
    # Calculate trades for this day (avg 0.187/day, so ~1 trade every 5 days)
    expected_trades_today = TRADES_PER_DAY
    
    # Use probabilistic approach
    trades_today = np.random.poisson(expected_trades_today) if expected_trades_today > 0 else 0
    
    for _ in range(trades_today):
        if trade_idx < len(median_trades):
            day_pnl += median_trades[trade_idx]['pnl']
            trade_idx += 1
    
    current_capital += day_pnl
    position = current_capital * LEVERAGE
    ret = (current_capital - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    
    print(f"{day:<4} {trades_today:<7} ${position:<11,.0f} ${day_pnl:<+11,.2f} ${current_capital:<11,.2f} {ret:>+8.2f}%")

print()
print("="*90)
print("WEEKLY COMPOUNDING BREAKDOWN (MEDIAN PATH)")
print("="*90)
print()

# Calculate weekly stats
print(f"{'Week':<6} {'Start':<12} {'End':<12} {'Position':<12} {'Weekly P&L':<12} {'Growth':<10}")
print("-"*65)

for week in range(1, 5):
    start_cap = INITIAL_CAPITAL
    end_cap = INITIAL_CAPITAL
    for day in range((week-1)*7+1, min(week*7+1, 31)):
        idx = day - 1
        if idx < len(median_trades):
            # Add trade contributions
            pass  # Already aggregated above
    
    # Recalculate from median trades
    week_start_trade = (week - 1) * int(7 * TRADES_PER_DAY)
    week_end_trade = week * int(7 * TRADES_PER_DAY)
    
    if week_start_trade < len(median_trades):
        week_start_cap = median_trades[week_start_trade]['capital'] if week_start_trade > 0 else INITIAL_CAPITAL
        week_end_cap = median_trades[min(week_end_trade, len(median_trades)-1)]['capital']
        week_pnl = week_end_cap - week_start_cap
        week_position = week_end_cap * LEVERAGE
        week_growth = (week_end_cap - week_start_cap) / week_start_cap * 100
        
        print(f"  Week {week}  ${week_start_cap:>10,.2f}   ${week_end_cap:>10,.2f}   "
              f"${week_position:>10,.0f}   ${week_pnl:>+10,.2f}   {week_growth:>+8.2f}%")

print()
print("="*90)
print("PROJECTED GROWTH IF COMPOUNDING CONTINUES")
print("="*90)
print()

# Run longer simulations
periods = [
    ("30 Days", 30, num_trades_30),
    ("90 Days", 90, int(90 * TRADES_PER_DAY)),
    ("180 Days", 180, int(180 * TRADES_PER_DAY)),
    ("365 Days", 365, int(365 * TRADES_PER_DAY)),
]

print(f"{'Period':<12} {'Days':<8} {'Trades':<8} {'Median Final':<15} {'Median Return':<15}")
print("-"*65)

for label, days, trades in periods:
    sims = []
    for _ in range(500):  # 500 sims for longer periods
        _, final = simulate_trades(INITIAL_CAPITAL, trades, LEVERAGE)
        sims.append(final)
    
    median_final = np.median(sims)
    median_ret = (median_final - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    print(f"{label:<12} {days:<8} {trades:<8} ${median_final:<13,.2f} {median_ret:>+13.1f}%")

print()
print("="*90)
print("KEY INSIGHTS")
print("="*90)
print()

median_final = median_result['final']
median_ret = (median_final - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100

print(f"1. COMPOUNDING EFFECT:")
print(f"   Starting Position:   ${INITIAL_CAPITAL * LEVERAGE:,.0f}")
print(f"   Ending Position:    ${median_final * LEVERAGE:,.0f}")
print(f"   Position Growth:   {((median_final / INITIAL_CAPITAL) - 1) * 100:+.1f}%")
print()

print(f"2. MEDIAN 30-DAY PERFORMANCE:")
print(f"   Starting Capital:   ${INITIAL_CAPITAL}")
print(f"   Final Capital:     ${median_final:.2f}")
print(f"   Total Return:       {median_ret:+.2f}%")
print(f"   Best Case (90th):   ${lucky_result['final']:.2f} ({(lucky_result['final']/INITIAL_CAPITAL-1)*100:+.1f}%)")
print(f"   Worst Case (10th):  ${unlucky_result['final']:.2f} ({(unlucky_result['final']/INITIAL_CAPITAL-1)*100:+.1f}%)")
print()

print(f"3. VARIANCE IS HIGH WITH LEVERAGE:")
print(f"   10th percentile:   {returns[int(len(returns)*0.1)]:+.1f}%")
print(f"   50th percentile:   {returns[len(returns)//2]:+.1f}%")
print(f"   90th percentile:   {returns[int(len(returns)*0.9)]:+.1f}%")
print()

print(f"4. TRADE PROGRESSION:")
first_trade_pnl = median_trades[0]['pnl']
last_trade_pnl = median_trades[-1]['pnl']
first_position = INITIAL_CAPITAL * LEVERAGE
last_position = median_trades[-1]['capital'] * LEVERAGE

print(f"   First trade P&L:    ${first_trade_pnl:+.4f} (position: ${first_position:,.0f})")
print(f"   Last trade P&L:     ${last_trade_pnl:+.4f} (position: ${last_position:,.0f})")
print(f"   Position growth:    {((last_position / first_position) - 1) * 100:+.1f}%")
print()

print("="*90)
print("CONCLUSION")
print("="*90)
print()
print(f"With 100:1 leverage and ${INITIAL_CAPITAL} starting capital:")
print()
print(f"  • Median 30-day return: {median_ret:+.2f}%")
print(f"  • Position grows as profits compound")
print(f"  • High variance: results range from {returns[int(len(returns)*0.1)]:+.0f}% to {returns[int(len(returns)*0.9)]:+.0f}%")
print()
print(f"  ⚠️  LEVERAGE AMPLIFIES BOTH GAINS AND LOSSES")
print(f"  ⚠️  Variance can cause significant deviation from expected")
print()
print("="*90)
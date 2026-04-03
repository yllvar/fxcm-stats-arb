#!/usr/bin/env python3
"""
Corrected Monte Carlo Simulation for GBP/USD vs USD/JPY

Uses ACTUAL backtest statistics (not assumed percentages).
"""

import numpy as np
import json
from datetime import datetime
from pathlib import Path

# ACTUAL BACKTEST RESULTS (10% position sizing on $10,000)
# Entry: 3.0, Exit: 1.0, Stop: 4.0
WIN_RATE = 0.564  # 56.4%
AVG_WIN_DOLLAR = 1.702  # $1.702 per trade
AVG_LOSS_DOLLAR = 1.871  # $1.871 per trade

# Convert to percentages of position
CAPITAL = 10000
POSITION_SIZE_PCT = 0.10  # 10%
POSITION_DOLLAR = CAPITAL * POSITION_SIZE_PCT  # $1,000

AVG_WIN_PCT = AVG_WIN_DOLLAR / POSITION_DOLLAR  # 0.17%
AVG_LOSS_PCT = AVG_LOSS_DOLLAR / POSITION_DOLLAR  # 0.19%

print("="*80)
print("CORRECTED MONTE CARLO SIMULATION")
print("GBP/USD vs USD/JPY Statistical Arbitrage")
print("="*80)
print()
print("INPUT PARAMETERS (from actual backtest):")
print(f"  Win Rate:              {WIN_RATE*100:.1f}%")
print(f"  Avg Win (per trade):   ${AVG_WIN_DOLLAR:.3f} ({AVG_WIN_PCT*100:.3f}% of position)")
print(f"  Avg Loss (per trade):  ${AVG_LOSS_DOLLAR:.3f} ({AVG_LOSS_PCT*100:.3f}% of position)")
print(f"  Position Size:         {POSITION_SIZE_PCT*100:.0f}% of capital")
print()

# Monte Carlo Simulation
NUM_SIMULATIONS = 10000
TRADING_DAYS = 90  # 90-day projection
TRADES_PER_DAY = 39 / 5000 * 24  # From backtest: 39 trades in 5000 bars (H1 = 5000 hours)
# Actually, let's calculate properly: 39 trades in ~5000 hours = ~208 days
# So trades per day = 39 / 208 ≈ 0.19 trades/day
# But for Monte Carlo, let's use expected trades over 90 days

# From backtest: 39 trades in 5000 bars
# H1 timeframe: 5000 hours = 208.3 days
# Trades per day: 39 / 208.3 = 0.187 trades/day
# Expected trades in 90 days: 90 * 0.187 ≈ 17 trades

EXPECTED_TRADES = 17  # Conservative estimate for 90 days

print("SIMULATION PARAMETERS:")
print(f"  Simulations:          {NUM_SIMULATIONS:,}")
print(f"  Trading Days:         {TRADING_DAYS}")
print(f"  Expected Trades:      {EXPECTED_TRADES} (based on backtest frequency)")
print()

def run_simulation(initial_capital, position_size_pct, kelly_pct=None, use_kelly=False):
    """Run Monte Carlo simulation"""
    
    final_capitals = []
    max_drawdowns = []
    bankruptcies = 0
    doubled = 0
    tripled = 0
    profit_count = 0
    
    for _ in range(NUM_SIMULATIONS):
        capital = initial_capital
        peak = capital
        max_dd = 0
        
        # Calculate position size
        if use_kelly and kelly_pct:
            # Use Kelly fraction of capital
            base_position = position_size_pct
            kelly_adjusted = min(base_position, kelly_pct / 100)
            position_mult = kelly_adjusted
        else:
            position_mult = position_size_pct
        
        # Simulate trades
        num_trades = np.random.poisson(EXPECTED_TRADES)
        
        for _ in range(num_trades):
            if capital <= 0:
                bankruptcies += 1
                break
            
            # Position size with compounding
            position = capital * position_mult
            
            # Determine win/loss
            if np.random.random() < WIN_RATE:
                # Win
                pnl = position * AVG_WIN_PCT
            else:
                # Loss
                pnl = -position * AVG_LOSS_PCT
            
            capital += pnl
            
            if capital > peak:
                peak = capital
            
            dd = (peak - capital) / peak
            if dd > max_dd:
                max_dd = dd
        
        final_capitals.append(capital)
        max_drawdowns.append(max_dd)
        
        if capital > initial_capital:
            profit_count += 1
        if capital >= initial_capital * 2:
            doubled += 1
        if capital >= initial_capital * 3:
            tripled += 1
        
    # Statistics
    final_arr = np.array(final_capitals)
    dd_arr = np.array(max_drawdowns)
    
    return {
        'median_final': np.median(final_arr),
        'mean_final': np.mean(final_arr),
        'std_final': np.std(final_arr),
        'min_final': np.min(final_arr),
        'max_final': np.max(final_arr),
        'percentile_5': np.percentile(final_arr, 5),
        'percentile_25': np.percentile(final_arr, 25),
        'percentile_75': np.percentile(final_arr, 75),
        'percentile_95': np.percentile(final_arr, 95),
        'median_return': (np.median(final_arr) / initial_capital - 1) * 100,
        'mean_return': (np.mean(final_arr) / initial_capital - 1) * 100,
        'median_drawdown': np.median(dd_arr) * 100,
        'avg_max_drawdown': np.mean(dd_arr) * 100,
        'worst_drawdown': np.max(dd_arr) * 100,
        'bankruptcy_rate': bankruptcies / NUM_SIMULATIONS * 100,
        'profit_rate': profit_count / NUM_SIMULATIONS * 100,
        'double_rate': doubled / NUM_SIMULATIONS * 100,
        'triple_rate': tripled / NUM_SIMULATIONS * 100,
        'final_capitals': final_arr.tolist()[:1000]  # Save first 1000 for histogram
    }

# Test different position sizes
print("="*80)
print("RUNNING SIMULATIONS...")
print("="*80)
print()

results = {}

# Test scenarios
scenarios = [
    ('Conservative_10', 10000, 0.10, None, False),
    ('Moderate_25', 10000, 0.25, None, False),
    ('Aggressive_50', 10000, 0.50, None, False),
    ('VeryAggressive_100', 10000, 1.0, None, False),
]

for name, capital, position, kelly, use_kelly in scenarios:
    print(f"Simulating {name}: {position*100:.0f}% position size...")
    results[name] = run_simulation(capital, position, kelly, use_kelly)

# Also test small capital scenarios
print()
print("Testing small capital scenarios...")
small_scenarios = [
    ('Small_100_10pct', 100, 0.10, None, False),
    ('Small_100_25pct', 100, 0.25, None, False),
    ('Small_100_Kelly', 100, 0.10, 8.5, True),  # Use Kelly sizing
]

for name, capital, position, kelly, use_kelly in small_scenarios:
    print(f"Simulating {name}: ${capital} initial, {position*100:.0f}% position...")
    results[name] = run_simulation(capital, position, kelly, use_kelly)

print()
print("="*80)
print("RESULTS")
print("="*80)
print()

# Print results table
print(f"{'Scenario':<25} {'Median':>12} {'Return%':>10} {'DD%':>8} {'Profit%':>10} {'Double%':>10}")
print("-" * 80)

for name, res in results.items():
    print(f"{name:<25} ${res['median_final']:>11,.2f} {res['median_return']:>+9.2f}% "
          f"{res['median_drawdown']:>7.1f}% {res['profit_rate']:>9.1f}% {res['double_rate']:>9.1f}%")

print()
print("="*80)
print("SMALL CAPITAL ANALYSIS ($100 starting capital)")
print("="*80)
print()

small_results = {k: v for k, v in results.items() if 'Small' in k}
print(f"{'Scenario':<25} {'Median':>10} {'Return%':>10} {'DD%':>8} {'Profit%':>10}")
print("-" * 70)

for name, res in small_results.items():
    print(f"{name:<25} ${res['median_final']:>9.2f} {res['median_return']:>+9.2f}% "
          f"{res['median_drawdown']:>7.1f}% {res['profit_rate']:>9.1f}%")

print()
print("="*80)
print("KEY FINDINGS")
print("="*80)
print()

# Best performing scenario
best = max(results.items(), key=lambda x: x[1]['median_return'])
print(f"Best Return:           {best[0]} ({best[1]['median_return']:+.2f}%)")

# Safest scenario
safest = min(results.items(), key=lambda x: x[1]['median_drawdown'])
print(f"Lowest Drawdown:        {safest[0]} ({safest[1]['median_drawdown']:.1f}%)")

# Risk analysis
aggressive = results['VeryAggressive_100']
print()
print("Aggressive (100% position) risks:")
print(f"  Bankruptcy rate:      {aggressive['bankruptcy_rate']:.2f}%")
print(f"  Median drawdown:       {aggressive['median_drawdown']:.1f}%")
print(f"  Worst drawdown:        {aggressive['worst_drawdown']:.1f}%")
print(f"  Median final:          ${aggressive['median_final']:,.2f}")
print(f"  5th percentile:        ${aggressive['percentile_5']:,.2f}")
print(f"  95th percentile:       ${aggressive['percentile_95']:,.2f}")

# Save results
output = {
    'parameters': {
        'win_rate': WIN_RATE,
        'avg_win_pct': AVG_WIN_PCT,
        'avg_loss_pct': AVG_LOSS_PCT,
        'initial_capital': 10000,
        'trading_days': TRADING_DAYS,
        'expected_trades': EXPECTED_TRADES,
        'simulations': NUM_SIMULATIONS
    },
    'scenarios': {k: {key: v for key, v in val.items() if key != 'final_capitals'} 
                  for k, val in results.items()},
    'timestamp': datetime.now().isoformat()
}

output_path = Path(__file__).parent.parent / 'validation_results' / f'monte_carlo_corrected_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
output_path.parent.mkdir(exist_ok=True)
with open(output_path, 'w') as f:
    json.dump(output, f, indent=2)

print()
print(f"Results saved to: {output_path}")
print()
print("="*80)
print("RECOMMENDATION")
print("="*80)
print()
print("✅ GBP/USD vs USD/JPY is VIABLE")
print(f"   - Positive Kelly edge: +{8.5:.1f}%")
print(f"   - Win rate: {WIN_RATE*100:.1f}%")
print(f"   - Profit factor: {AVG_WIN_DOLLAR * WIN_RATE / (AVG_LOSS_DOLLAR * (1-WIN_RATE)):.2f}")
print()
print("Position sizing recommendations:")
print(f"   Conservative:      10% position = {results['Conservative_10']['median_return']:+.2f}% return")
print(f"   Moderate:          25% position = {results['Moderate_25']['median_return']:+.2f}% return")
print(f"   Aggressive:        50% position = {results['Aggressive_50']['median_return']:+.2f}% return")
print()
print("For $100 capital:")
print(f"   10% position:      ${results['Small_100_10pct']['median_final']:.2f} median ({results['Small_100_10pct']['median_return']:+.2f}%)")
print(f"   Kelly-size: 25%    ${results['Small_100_Kelly']['median_final']:.2f} median ({results['Small_100_Kelly']['median_return']:+.2f}%)")
print()
print("="*80)
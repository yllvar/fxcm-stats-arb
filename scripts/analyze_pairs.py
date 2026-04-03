#!/usr/bin/env python3
"""
Pair Analysis: Find best instrument pairs for statistical arbitrage

Analyzes correlations, spread volatility, and mean reversion potential
for all available pair combinations.
"""

import pandas as pd
import numpy as np
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

# Load data
BASE_DIR = Path(__file__).parent.parent / 'data'

def load_pair_data(pair: str) -> pd.DataFrame:
    """Load OHLCV data for a pair"""
    path = BASE_DIR / pair / 'ohlcv' / f'{pair}-H1-COMBINED.csv'
    if path.exists():
        df = pd.read_csv(path, parse_dates=['datetime'])
        df.set_index('datetime', inplace=True)
        return df[['close']].rename(columns={'close': pair})
    return None

print("=" * 80)
print("PAIR CORRELATION ANALYSIS FOR STATISTICAL ARBITRAGE")
print("=" * 80)

# Load all available pairs
pairs = {}
for pair in ['EURUSD', 'GBPUSD', 'USDJPY', 'GBPJPY']:
    df = load_pair_data(pair)
    if df is not None:
        pairs[pair] = df
        print(f"Loaded {pair}: {len(df)} bars ({df.index[0]} to {df.index[-1]})")

# Construct synthetic EUR/JPY
if 'EURUSD' in pairs and 'USDJPY' in pairs:
    eurusd = pairs['EURUSD']['EURUSD']
    usdjpy = pairs['USDJPY']['USDJPY']
    # Align data
    combined = pd.DataFrame({'EURUSD': eurusd, 'USDJPY': usdjpy}).dropna()
    pairs['EURJPY'] = pd.DataFrame(
        {'EURJPY': combined['EURUSD'] * combined['USDJPY']},
        index=combined.index
    )
    print(f"Constructed EURJPY: {len(pairs['EURJPY'])} bars")

print()

# Define pair combinations to analyze
pair_combos = [
    ('EURUSD', 'GBPUSD', 'Current strategy'),
    ('EURUSD', 'USDJPY', 'Cross-currency'),
    ('EURUSD', 'EURJPY', 'Same base (EUR)'),
    ('GBPUSD', 'USDJPY', 'Cross-currency'),
    ('GBPUSD', 'GBPJPY', 'Same base (GBP)'),
    ('USDJPY', 'GBPJPY', 'Cross-currency'),
    ('EURUSD', 'GBPJPY', 'Cross-currency'),
    ('EURJPY', 'GBPJPY', 'Same quote (JPY)'),
]

# Analyze each combination
results = []

print("Analyzing pair combinations...")
print("=" * 80)

for pair1, pair2, description in pair_combos:
    if pair1 not in pairs or pair2 not in pairs:
        continue
    
    # Get data
    p1 = pairs[pair1][pair1]
    p2 = pairs[pair2][pair2]
    
    # Align data
    aligned = pd.DataFrame({pair1: p1, pair2: p2}).dropna()
    if len(aligned) < 100:
        continue
    
    # Calculate returns
    ret1 = aligned[pair1].pct_change().dropna()
    ret2 = aligned[pair2].pct_change().dropna()
    
    # Align returns
    aligned_ret = pd.DataFrame({pair1: ret1, pair2: ret2}).dropna()
    
    if len(aligned_ret) < 100:
        continue
    
    # Calculate correlation (20-period rolling, then mean)
    rolling_corr = aligned_ret[pair1].rolling(20).corr(aligned_ret[pair2])
    avg_corr = rolling_corr.dropna().mean()
    corr_std = rolling_corr.dropna().std()
    
    # Calculate spread
    spread = aligned_ret[pair1] - aligned_ret[pair2]
    
    # Spread statistics
    spread_mean = spread.mean()
    spread_std = spread.std()
    spread_skew = spread.skew()
    spread_kurt = spread.kurtosis()
    
    # Z-score statistics (current spread vs 20-period mean)
    lookback = 20
    spread_rolling_mean = spread.rolling(lookback).mean()
    spread_rolling_std = spread.rolling(lookback).std()
    zscore = (spread - spread_rolling_mean) / spread_rolling_std
    
    # Z-score extremes (for entry signals)
    zscore_extreme_pos = (zscore > 2.0).sum()
    zscore_extreme_neg = (zscore < -2.0).sum()
    total_extremes = zscore_extreme_pos + zscore_extreme_neg
    
    # How often does spread exceed 2 std? (opportunity frequency)
    extreme_freq_pct = total_extremes / len(zscore.dropna()) * 100
    
    # Mean reversion speed (how quickly spread returns to mean)
    # Calculate autocorrelation of spread changes
    spread_change = spread.diff().dropna()
    autocorr = spread_change.autocorr(lag=1) if len(spread_change) > 1 else 0
    
    # Half-life of mean reversion (lower = faster reversion)
    # Using Ornstein-Uhlenbeck process approximation
    try:
        spread_lag = spread.shift(1)
        spread_ret = spread.diff()
        valid = spread_lag.notna() & spread_ret.notna()
        if valid.sum() > 20:
            # Regression: spread_ret = a + b * spread_lag
            from numpy.linalg import lstsq
            X = np.column_stack([np.ones(valid.sum()), spread_lag[valid].values])
            y = spread_ret[valid].values
            coef =lstsq(X, y, rcond=None)[0]
            b = coef[1]
            if b < 0:
                half_life = -np.log(2) / b
            else:
                half_life = np.inf  # No mean reversion
        else:
            half_life = np.inf
    except:
        half_life = np.inf
    
    # Profit potential score:
    # Higher spread_std = larger moves
    # Higher extreme_freq = more opportunities
    # Lower half_life = faster mean reversion
    # Score = spread_std * extreme_freq * (1/days) * 10000
    # Higher score = better candidate
    days_to_revert = min(half_life, 100)  # Cap at 100
    profit_potential = (spread_std * 10000) * extreme_freq_pct / days_to_revert
    
    results.append({
        'Pair1': pair1,
        'Pair2': pair2,
        'Description': description,
        'Correlation': avg_corr,
        'Corr_Std': corr_std,
        'Spread_Mean%': spread_mean * 100,
        'Spread_Std%': spread_std * 100,
        'Extreme_Freq%': extreme_freq_pct,
        'Half_Life': half_life,
        'Autocorr': autocorr,
        'Profit_Potential': profit_potential,
        'Total_Bars': len(aligned_ret)
    })

# Create results dataframe
results_df = pd.DataFrame(results)

# Sort by profit potential
results_df = results_df.sort_values('Profit_Potential', ascending=False)

print("\n" + "=" * 80)
print("RESULTS: SORTED BY PROFIT POTENTIAL")
print("=" * 80)
print()

# Format output
for idx, row in results_df.iterrows():
    print(f"\n{row['Pair1']} vs {row['Pair2']} ({row['Description']})")
    print("-" * 60)
    print(f"  Correlation:        {row['Correlation']:.4f} (±{row['Corr_Std']:.4f})")
    print(f"  Spread Std:         {row['Spread_Std%']:.4f}% (volatility)")
    print(f"  Mean:                {row['Spread_Mean%']:.6f}%")
    print(f"  Extreme Frequency:   {row['Extreme_Freq%']:.2f}% (Z>2)")
    print(f"  Half-Life:         {row['Half_Life']:.1f} bars (reversion speed)")
    print(f"  Autocorrelation:     {row['Autocorr']:.4f}")
    print(f"  PROFIT POTENTIAL:   {row['Profit_Potential']:.2f}")
    
    # Recommendation
    if row['Profit_Potential'] > 1.0:
        rec = "⭐ EXCELLENT - Strong candidate"
    elif row['Profit_Potential'] > 0.5:
        rec = "✅ GOOD - Worth testing"
    elif row['Profit_Potential'] > 0.2:
        rec = "⚠️ MODERATE - Lower potential"
    else:
        rec = "❌ WEAK - Not recommended"
    print(f"  Verdict:            {rec}")

print("\n" + "=" * 80)
print("SUMMARY TABLE")
print("=" * 80)
print()

summary = results_df[['Pair1', 'Pair2', 'Correlation', 'Spread_Std%', 
                       'Extreme_Freq%', 'Half_Life', 'Profit_Potential']].copy()
summary.columns = ['Pair 1', 'Pair 2', 'Corr', 'Spread%', 'Extreme%', 'HalfLife', 'Potential']
print(summary.to_string(index=False))

print("\n" + "=" * 80)
print("RECOMMENDATION")
print("=" * 80)
best = results_df.iloc[0]
print(f"\nBest pair: {best['Pair1']} vs {best['Pair2']}")
print(f"  - Correlation: {best['Correlation']:.4f}")
print(f"  - Spread volatility: {best['Spread_Std%']:.4f}%")
print(f"  - Profit potential score: {best['Profit_Potential']:.2f}")

# Compare to current strategy
current = results_df[results_df['Description'] == 'Current strategy'].iloc[0] if 'Current strategy' in results_df['Description'].values else None
if current is not None:
    improvement = (best['Profit_Potential'] / current['Profit_Potential'] - 1) * 100
    print(f"\nImprovement over current (EUR/USD vs GBP/USD): {improvement:+.1f}%")

print("\n" + "=" * 80)

# Save results
output_file = BASE_DIR.parent / 'pair_analysis_results.csv'
results_df.to_csv(output_file, index=False)
print(f"\nResults saved to: {output_file}")
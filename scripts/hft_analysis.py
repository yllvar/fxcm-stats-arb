#!/usr/bin/env python3
"""
HFT Statistical Arbitrage Analysis
Uses M5 data to find optimal pairs and parameters
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pandas as pd
import numpy as np
from scipy import stats
from itertools import combinations

def load_m5_data():
    """Load all M5 data files"""
    # Go up to project root
    base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    pairs = ['GBPUSD', 'EURUSD', 'USDJPY', 'GBPJPY']
    data = {}
    
    for p in pairs:
        path = os.path.join(base, f'data/{p}/{p}5.csv')
        if os.path.exists(path):
            df = pd.read_csv(path, sep='\t', header=None,
                           names=['datetime', 'open', 'high', 'low', 'close', 'volume'],
                           parse_dates=['datetime'])
            df.set_index('datetime', inplace=True)
            data[p] = df
            print(f"Loaded {p} M5: {len(df)} bars")
    
    return data

def calculate_cointegration(series1, series2):
    """Test for cointegration using ADF test on spread"""
    from statsmodels.tsa.stattools import adfuller
    
    # Calculate spread using log prices
    log1 = np.log(series1)
    log2 = np.log(series2)
    
    # Test both directions
    spread1 = log1 - log2
    spread2 = log2 - log1
    
    result1 = adfuller(spread1.dropna())
    result2 = adfuller(spread2.dropna())
    
    # Return p-values (lower is better for cointegration)
    return result1[1], result2[1]

def calculate_spread_metrics(df, pair1, pair2, method='ratio'):
    """Calculate spread using different methods"""
    
    if method == 'ratio':
        # Price ratio
        spread = df[pair1] / df[pair2]
        spread_z = (spread - spread.mean()) / spread.std()
        
    elif method == 'returns_diff':
        # Returns difference
        r1 = df[pair1].pct_change()
        r2 = df[pair2].pct_change()
        spread = r1 - r2
        spread_z = spread / spread.std()
        
    elif method == 'log_ratio':
        # Log price ratio
        spread = np.log(df[pair1]) - np.log(df[pair2])
        spread_z = (spread - spread.mean()) / spread.std()
    
    return spread_z

def backtest_hft(df, pair1, pair2, lookback, entry, exit_thresh, stop_loss, spread_method='ratio'):
    """
    HFT backtest with proper position sizing
    """
    # Calculate returns
    r1 = df[pair1].pct_change()
    r2 = df[pair2].pct_change()
    
    # Calculate spread z-score
    if spread_method == 'ratio':
        spread = df[pair1] / df[pair2]
    else:
        spread = np.log(df[pair1]) - np.log(df[pair2])
    
    spread_mean = spread.rolling(lookback).mean()
    spread_std = spread.rolling(lookback).std()
    zscore = (spread - spread_mean) / spread_std
    
    # Trading logic
    capital = 100
    position = 0  # 0=none, 1=long, -1=short
    entry_r1 = entry_r2 = 0
    trades = []
    
    for i in range(lookback + 1, len(df)):
        z = zscore.iloc[i]
        
        if pd.isna(z):
            continue
        
        # PnL calculation (simplified for speed)
        if position == 1:
            # Long spread: long pair1, short pair2
            pnl = (r1.iloc[i] - r2.iloc[i]) * capital * 100  # 100:1 leverage
            
            if z > -exit_thresh:
                trades.append(pnl)
                capital += pnl
                position = 0
            elif z < -stop_loss:
                trades.append(pnl)
                capital += pnl
                position = 0
                
        elif position == -1:
            # Short spread: short pair1, long pair2
            pnl = -(r1.iloc[i] - r2.iloc[i]) * capital * 100
            
            if z < exit_thresh:
                trades.append(pnl)
                capital += pnl
                position = 0
            elif z > stop_loss:
                trades.append(pnl)
                capital += pnl
                position = 0
        
        # Entry logic
        if position == 0:
            if z < -entry:
                position = 1
            elif z > entry:
                position = -1
    
    if not trades:
        return None
    
    # Calculate metrics
    winning = [t for t in trades if t > 0]
    losing = [t for t in trades if t < 0]
    
    wr = len(winning) / len(trades) * 100
    avg_win = np.mean(winning) if winning else 0
    avg_loss = abs(np.mean(losing)) if losing else 0
    pf = sum(winning) / abs(sum(losing)) if losing else float('inf')
    kelly = (wr/100) * (avg_win/avg_loss) - (1-wr/100) if avg_loss > 0 else 0
    
    return {
        'trades': len(trades),
        'win_rate': wr,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': pf,
        'kelly': kelly * 100,
        'return': (capital - 100) / 100 * 100,
        'trades_per_day': len(trades) / (len(df) / 288)  # 288 5-min bars per day
    }

def main():
    print("=" * 80)
    print("HFT STATISTICAL ARBITRAGE ANALYSIS")
    print("Testing all pairs with M5 data")
    print("=" * 80)
    print()
    
    # Load data
    data = load_m5_data()
    print()
    
    # Test all pair combinations
    pair_names = list(data.keys())
    pair_combos = list(combinations(pair_names, 2))
    
    print(f"Testing {len(pair_combos)} pair combinations...")
    print()
    
    results = []
    
    for pair1, pair2 in pair_combos:
        print(f"\n{'='*80}")
        print(f"Testing: {pair1} vs {pair2}")
        print('='*80)
        
        # Align data
        df = pd.DataFrame({
            pair1: data[pair1]['close'],
            pair2: data[pair2]['close']
        }).dropna()
        
        print(f"Aligned data: {len(df)} bars")
        
        # Calculate correlation
        corr = df[pair1].pct_change().corr(df[pair2].pct_change())
        print(f"Return correlation: {corr:.3f}")
        
        # Test different spread methods
        spread_methods = ['ratio', 'log_ratio', 'returns_diff']
        
        for method in spread_methods:
            print(f"\n  Testing {method} method:")
            
            # Test different parameters
            test_params = [
                (5, 1.0, 0.2, 1.5),   # Very fast
                (10, 1.0, 0.2, 1.5),
                (10, 1.5, 0.3, 2.0),
                (15, 1.5, 0.3, 2.0),
                (20, 2.0, 0.5, 2.5),
            ]
            
            for lookback, entry, exit_thresh, stop in test_params:
                result = backtest_hft(df, pair1, pair2, lookback, entry, exit_thresh, stop, method)
                
                if result and result['trades'] > 20:
                    results.append({
                        'pair': f"{pair1}-{pair2}",
                        'method': method,
                        'lookback': lookback,
                        'entry': entry,
                        'exit': exit_thresh,
                        'stop': stop,
                        **result
                    })
                    
                    if result['kelly'] > 0:
                        print(f"    ✓ POSITIVE EDGE! LB={lookback}, E={entry}, Ex={exit_thresh}, S={stop}")
                        print(f"      Trades: {result['trades']}, WR: {result['win_rate']:.1f}%, "
                              f"PF: {result['profit_factor']:.2f}, Kelly: {result['kelly']:.1f}%, "
                              f"Trades/day: {result['trades_per_day']:.1f}")
    
    # Sort by Kelly and show best
    results_df = pd.DataFrame(results)
    if len(results_df) > 0:
        results_df = results_df.sort_values('kelly', ascending=False)
    
    print("\n" + "=" * 80)
    print("TOP RESULTS BY KELLY EDGE")
    print("=" * 80)
    print()
    
    if len(results_df) == 0:
        print("No results found!")
        return
    
    print(f"{'Pair':<20} {'Method':<12} {'LB':>3} {'E':>4} {'Ex':>4} {'S':>4} {'Trades':>6} {'WR%':>5} {'PF':>5} {'Kelly%':>7} {'%/day':>6}")
    print("-" * 90)
    
    for _, row in results_df.head(10).iterrows():
        print(f"{row['pair']:<20} {row['method']:<12} {row['lookback']:>3} {row['entry']:>4.1f} "
              f"{row['exit']:>4.1f} {row['stop']:>4.1f} {row['trades']:>6} {row['win_rate']:>5.1f} "
              f"{row['profit_factor']:>5.2f} {row['kelly']:>7.1f} {row['return']/30:>6.1f}")
    
    # Monte Carlo for best result
    if len(results_df) > 0 and results_df.iloc[0]['kelly'] > 0:
        best = results_df.iloc[0]
        
        print("\n" + "=" * 80)
        print("MONTE CARLO SIMULATION FOR BEST RESULT")
        print("=" * 80)
        print()
        print(f"Best: {best['pair']} with Kelly={best['kelly']:.1f}%")
        print(f"Parameters: LB={best['lookback']}, E={best['entry']}, Ex={best['exit']}, S={best['stop']}")
        print()
        
        # Monte Carlo simulation
        n_sims = 1000
        final_capitals = []
        
        for _ in range(n_sims):
            capital = 100
            for _ in range(best['trades']):
                if np.random.random() < best['win_rate'] / 100:
                    capital += best['avg_win']
                else:
                    capital -= best['avg_loss']
            final_capitals.append(capital)
        
        final_capitals = np.array(final_capitals)
        returns = (final_capitals - 100) / 100 * 100
        
        print(f"{'Percentile':<15} {'Final Capital':>15} {'Return':>10}")
        print("-" * 40)
        print(f"{'5th':<15} ${np.percentile(final_capitals, 5):>14.2f} {np.percentile(returns, 5):>+9.1f}%")
        print(f"{'25th':<15} ${np.percentile(final_capitals, 25):>14.2f} {np.percentile(returns, 25):>+9.1f}%")
        print(f"{'50th (Median)':<15} ${np.percentile(final_capitals, 50):>14.2f} {np.percentile(returns, 50):>+9.1f}%")
        print(f"{'75th':<15} ${np.percentile(final_capitals, 75):>14.2f} {np.percentile(returns, 75):>+9.1f}%")
        print(f"{'95th':<15} ${np.percentile(final_capitals, 95):>14.2f} {np.percentile(returns, 95):>+9.1f}%")
        
        # Compounding projection
        print("\n" + "=" * 80)
        print("30-DAY COMPOUNDING PROJECTION")
        print("=" * 80)
        print()
        
        trades_per_day = best['trades_per_day']
        avg_trade_return = (best['win_rate']/100 * best['avg_win'] - (1 - best['win_rate']/100) * best['avg_loss']) / 100
        
        capital = 100
        print(f"{'Day':>4} {'Capital':>12} {'Position':>12} {'Return':>8}")
        print("-" * 40)
        
        for day in range(1, 31):
            trades_today = int(trades_per_day)
            for _ in range(trades_today):
                if np.random.random() < best['win_rate'] / 100:
                    capital += best['avg_win'] * capital / 100
                else:
                    capital -= best['avg_loss'] * capital / 100
            
            position = capital * 100  # 100:1 leverage
            ret = (capital - 100) / 100 * 100
            print(f"{day:>4} ${capital:>11.2f} ${position:>11.0f} {ret:>+7.1f}%")

if __name__ == '__main__':
    main()

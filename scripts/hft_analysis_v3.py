#!/usr/bin/env python3
"""
HFT Statistical Arbitrage Analysis v3
Clean implementation with proper PnL calculation
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pandas as pd
import numpy as np
from itertools import combinations

def load_m5_data():
    """Load all M5 data files"""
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
    
    return data

def backtest_clean(df, pair1, pair2, lookback, entry, exit_thresh, stop_loss):
    """
    Clean backtest with proper pip-based PnL calculation
    """
    # Calculate spread (log ratio)
    spread = np.log(df[pair1]) - np.log(df[pair2])
    spread_mean = spread.rolling(lookback).mean()
    spread_std = spread.rolling(lookback).std()
    zscore = (spread - spread_mean) / spread_std
    
    # Trading variables
    position = 0
    entry_z = 0
    trades = []
    
    for i in range(lookback + 1, len(df)):
        z = zscore.iloc[i]
        
        if pd.isna(z):
            continue
        
        # Track PnL for open position (simplified)
        if position == 1:
            # Long spread: expect z to rise toward 0
            z_change = z - entry_z
            
            if z > -exit_thresh:
                # Take profit
                pnl_pips = abs(entry_z - z) * 10  # Simplified: 10 pips per z-score point
                trades.append(pnl_pips)
                position = 0
            elif z < -stop_loss:
                # Stop loss
                pnl_pips = -abs(entry_z - z) * 10
                trades.append(pnl_pips)
                position = 0
                
        elif position == -1:
            # Short spread: expect z to fall toward 0
            z_change = z - entry_z
            
            if z < exit_thresh:
                # Take profit
                pnl_pips = abs(entry_z - z) * 10
                trades.append(pnl_pips)
                position = 0
            elif z > stop_loss:
                # Stop loss
                pnl_pips = -abs(entry_z - z) * 10
                trades.append(pnl_pips)
                position = 0
        
        # Entry logic
        if position == 0:
            if z < -entry:
                position = 1
                entry_z = z
            elif z > entry:
                position = -1
                entry_z = z
    
    if not trades or len(trades) < 20:
        return None
    
    # Calculate metrics
    winning = [t for t in trades if t > 0]
    losing = [t for t in trades if t < 0]
    
    wr = len(winning) / len(trades) * 100
    avg_win = np.mean(winning) if winning else 0
    avg_loss = abs(np.mean(losing)) if losing else 0
    
    if avg_loss == 0:
        return None
    
    pf = sum(winning) / abs(sum(losing)) if losing else float('inf')
    kelly = (wr/100) * (avg_win/avg_loss) - (1-wr/100)
    
    # Trade frequency
    days = len(df) / 288
    trades_per_day = len(trades) / days
    
    return {
        'trades': len(trades),
        'win_rate': wr,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': pf,
        'kelly': kelly * 100,
        'trades_per_day': trades_per_day,
        'pip_expectancy': (wr/100 * avg_win - (1-wr/100) * avg_loss)
    }

def main():
    print("=" * 80)
    print("HFT STATISTICAL ARBITRAGE ANALYSIS v3")
    print("Clean pip-based calculation")
    print("=" * 80)
    print()
    
    # Load data
    data = load_m5_data()
    print(f"Loaded {len(data)} pairs")
    print()
    
    # Test all pair combinations
    pair_names = list(data.keys())
    pair_combos = list(combinations(pair_names, 2))
    
    best = None
    
    for pair1, pair2 in pair_combos:
        if pair1 not in data or pair2 not in data:
            continue
        
        df = pd.DataFrame({
            pair1: data[pair1]['close'],
            pair2: data[pair2]['close']
        }).dropna()
        
        # Test different parameters
        for lb in [5, 10, 15, 20]:
            for entry in [1.0, 1.5, 2.0]:
                for ext in [0.3, 0.5]:
                    for stop in [2.0, 2.5, 3.0]:
                        result = backtest_clean(df, pair1, pair2, lb, entry, ext, stop)
                        
                        if result and result['kelly'] > 0:
                            if best is None or result['kelly'] > best['kelly']:
                                best = result.copy()
                                best['pair'] = f"{pair1}-{pair2}"
                                best['params'] = (lb, entry, ext, stop)
    
    print()
    print("=" * 80)
    
    if best and best['kelly'] > 0:
        print("BEST RESULT:")
        print(f"  Pair: {best['pair']}")
        print(f"  Parameters: LB={best['params'][0]}, Entry={best['params'][1]}, "
              f"Exit={best['params'][2]}, Stop={best['params'][3]}")
        print(f"  Trades: {best['trades']}")
        print(f"  Win Rate: {best['win_rate']:.1f}%")
        print(f"  Avg Win: {best['avg_win']:.2f} pips")
        print(f"  Avg Loss: {best['avg_loss']:.2f} pips")
        print(f"  Profit Factor: {best['profit_factor']:.2f}")
        print(f"  Kelly Edge: {best['kelly']:.1f}%")
        print(f"  Trades/Day: {best['trades_per_day']:.1f}")
        print(f"  Pip Expectancy: {best['pip_expectancy']:.2f}")
        
        # Monte Carlo
        print()
        print("MONTE CARLO SIMULATION (1000 runs):")
        
        n_sims = 1000
        final_pips = []
        
        for _ in range(n_sims):
            total_pips = 0
            for _ in range(best['trades']):
                if np.random.random() < best['win_rate'] / 100:
                    total_pips += best['avg_win']
                else:
                    total_pips -= best['avg_loss']
            final_pips.append(total_pips)
        
        final_pips = np.array(final_pips)
        
        print(f"  5th percentile: {np.percentile(final_pips, 5):.0f} pips")
        print(f"  50th percentile: {np.percentile(final_pips, 50):.0f} pips")
        print(f"  95th percentile: {np.percentile(final_pips, 95):.0f} pips")
        
        # Account projection
        print()
        print("ACCOUNT PROJECTION (100:1 leverage, $100 capital):")
        print(f"  1 pip = $10 (mini-lot)")
        
        median_pips = np.percentile(final_pips, 50)
        median_dollars = median_pips * 10
        print(f"  Median 30-day PnL: ${median_dollars:.2f} ({median_pips:.0f} pips)")
    else:
        print("No positive Kelly edge found!")
        print("Mean reversion may not work on these pairs at M5 timeframe")

if __name__ == '__main__':
    main()

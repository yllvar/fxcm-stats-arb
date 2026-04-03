#!/usr/bin/env python3
"""
Quick HFT Analysis - Faster execution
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

def backtest(df, pair1, pair2, lookback, entry, exit_thresh, stop_loss):
    """Simple backtest"""
    spread = np.log(df[pair1]) - np.log(df[pair2])
    spread_mean = spread.rolling(lookback).mean()
    spread_std = spread.rolling(lookback).std()
    zscore = (spread - spread_mean) / spread_std
    
    position = 0
    entry_z = 0
    trades = []
    
    for i in range(lookback + 1, len(df)):
        z = zscore.iloc[i]
        if pd.isna(z):
            continue
        
        if position == 1:
            if z > -exit_thresh:
                pnl = abs(entry_z - z) * 10
                trades.append(pnl)
                position = 0
            elif z < -stop_loss:
                pnl = -abs(entry_z - z) * 10
                trades.append(pnl)
                position = 0
        elif position == -1:
            if z < exit_thresh:
                pnl = abs(entry_z - z) * 10
                trades.append(pnl)
                position = 0
            elif z > stop_loss:
                pnl = -abs(entry_z - z) * 10
                trades.append(pnl)
                position = 0
        
        if position == 0:
            if z < -entry:
                position = 1
                entry_z = z
            elif z > entry:
                position = -1
                entry_z = z
    
    if not trades or len(trades) < 20:
        return None
    
    winning = [t for t in trades if t > 0]
    losing = [t for t in trades if t < 0]
    
    wr = len(winning) / len(trades) * 100
    avg_win = np.mean(winning) if winning else 0
    avg_loss = abs(np.mean(losing)) if losing else 0
    
    if avg_loss == 0:
        return None
    
    pf = sum(winning) / abs(sum(losing)) if losing else float('inf')
    kelly = (wr/100) * (avg_win/avg_loss) - (1-wr/100)
    days = len(df) / 288
    
    return {
        'trades': len(trades),
        'win_rate': wr,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': pf,
        'kelly': kelly * 100,
        'trades_per_day': len(trades) / days,
        'expectancy': (wr/100 * avg_win - (1-wr/100) * avg_loss)
    }

def main():
    print("=" * 80)
    print("QUICK HFT ANALYSIS")
    print("=" * 80)
    
    data = load_m5_data()
    print(f"Loaded {len(data)} pairs")
    print()
    
    # Test key configurations
    configs = [
        (20, 2.0, 0.5, 2.5),
        (15, 1.5, 0.3, 2.0),
        (10, 1.0, 0.2, 1.5),
    ]
    
    pair_names = list(data.keys())
    
    print(f"{'Pair':<15} {'LB':>3} {'E':>4} {'Ex':>4} {'S':>4} {'Trades':>6} {'WR%':>5} {'PF':>5} {'Kelly%':>7} {'Pips/Day':>8}")
    print("-" * 80)
    
    best = None
    
    for pair1, pair2 in combinations(pair_names, 2):
        if pair1 not in data or pair2 not in data:
            continue
        
        df = pd.DataFrame({
            pair1: data[pair1]['close'],
            pair2: data[pair2]['close']
        }).dropna()
        
        for lb, entry, ext, stop in configs:
            result = backtest(df, pair1, pair2, lb, entry, ext, stop)
            
            if result:
                pips_per_day = result['trades_per_day'] * result['expectancy']
                
                print(f"{pair1+'-'+pair2:<15} {lb:>3} {entry:>4.1f} {ext:>4.1f} {stop:>4.1f} "
                      f"{result['trades']:>6} {result['win_rate']:>5.1f} {result['profit_factor']:>5.2f} "
                      f"{result['kelly']:>7.1f} {pips_per_day:>8.2f}")
                
                if best is None or result['kelly'] > best['kelly']:
                    best = result.copy()
                    best['pair'] = f"{pair1}-{pair2}"
                    best['params'] = (lb, entry, ext, stop)
                    best['pips_per_day'] = pips_per_day
    
    print()
    print("=" * 80)
    
    if best:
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
        print(f"  Pips/Day: {best['pips_per_day']:.2f}")
        
        # 30-day projection
        pips_30_days = best['pips_per_day'] * 30
        dollars_30_days = pips_30_days * 10  # $10 per pip for mini-lot
        
        print()
        print(f"30-DAY PROJECTION:")
        print(f"  Expected pips: {pips_30_days:.0f}")
        print(f"  Expected dollars: ${dollars_30_days:.2f}")

if __name__ == '__main__':
    main()

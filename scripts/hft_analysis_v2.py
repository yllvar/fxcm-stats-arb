#!/usr/bin/env python3
"""
HFT Statistical Arbitrage Analysis v2
Properly calculated with correct position sizing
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

def backtest_proper(df, pair1, pair2, lookback, entry, exit_thresh, stop_loss):
    """
    Properly calculated backtest with correct position sizing
    """
    # Calculate returns
    r1 = df[pair1].pct_change()
    r2 = df[pair2].pct_change()
    
    # Calculate spread z-score
    spread = np.log(df[pair1]) - np.log(df[pair2])
    spread_mean = spread.rolling(lookback).mean()
    spread_std = spread.rolling(lookback).std()
    zscore = (spread - spread_mean) / spread_std
    
    # Trading logic
    capital = 100.0
    position = 0
    entry_r1 = entry_r2 = 0
    trades = []
    
    SPREAD_COST = 0.00013  # 1.3 pips
    
    for i in range(lookback + 1, len(df)):
        z = zscore.iloc[i]
        
        if pd.isna(z):
            continue
        
        if position == 1:
            # Long spread: long pair1, short pair2
            pnl_pct = r1.iloc[i] - r2.iloc[i]
            pnl = pnl_pct * capital * 100  # 100:1 leverage
            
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
            pnl_pct = -(r1.iloc[i] - r2.iloc[i])
            pnl = pnl_pct * capital * 100
            
            if z < exit_thresh:
                trades.append(pnl)
                capital += pnl
                position = 0
            elif z > stop_loss:
                trades.append(pnl)
                capital += pnl
                position = 0
        
        if position == 0:
            if z < -entry:
                position = 1
                capital -= SPREAD_COST * capital * 100  # Entry cost
            elif z > entry:
                position = -1
                capital -= SPREAD_COST * capital * 100
    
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
    days = len(df) / 288  # 288 5-min bars per day
    trades_per_day = len(trades) / days
    
    # Expected return per trade
    exp_per_trade = (wr/100 * avg_win - (1-wr/100) * avg_loss) / capital * 100
    
    return {
        'trades': len(trades),
        'win_rate': wr,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': pf,
        'kelly': kelly * 100,
        'final_capital': capital,
        'return_pct': (capital - 100) / 100 * 100,
        'trades_per_day': trades_per_day,
        'exp_per_trade': exp_per_trade
    }

def main():
    print("=" * 80)
    print("HFT STATISTICAL ARBITRAGE ANALYSIS v2")
    print("Using M5 data with proper position sizing")
    print("=" * 80)
    print()
    
    # Load data
    data = load_m5_data()
    print(f"Loaded {len(data)} pairs")
    print()
    
    # Test pairs with optimized parameters
    test_cases = [
        ('EURUSD', 'USDJPY', 20, 2.0, 0.5, 2.5),  # Best from previous
        ('GBPUSD', 'GBPJPY', 20, 2.0, 0.5, 2.5),
        ('GBPUSD', 'USDJPY', 20, 2.0, 0.5, 2.5),
        ('GBPUSD', 'EURUSD', 20, 2.0, 0.5, 2.5),
    ]
    
    print(f"{'Pair':<20} {'LB':>3} {'Trades':>6} {'WR%':>5} {'AvgW':>8} {'AvgL':>8} {'PF':>5} {'Kelly%':>7} {'Ret%':>7} {'%/day':>6}")
    print("-" * 95)
    
    best = None
    
    for pair1, pair2, lb, entry, ext, stop in test_cases:
        if pair1 not in data or pair2 not in data:
            continue
        
        df = pd.DataFrame({
            pair1: data[pair1]['close'],
            pair2: data[pair2]['close']
        }).dropna()
        
        # Test multiple parameter sets
        for lb in [10, 15, 20, 30]:
            for entry in [1.5, 2.0, 2.5]:
                for ext in [0.3, 0.5]:
                    for stop in [2.0, 2.5, 3.0]:
                        result = backtest_proper(df, pair1, pair2, lb, entry, ext, stop)
                        
                        if result and result['kelly'] > 0:
                            if best is None or result['kelly'] > best['kelly']:
                                best = result.copy()
                                best['pair'] = f"{pair1}-{pair2}"
                                best['params'] = (lb, entry, ext, stop)
                            
                            if result['kelly'] > 5:
                                print(f"{pair1+'-'+pair2:<20} {lb:>3} {result['trades']:>6} {result['win_rate']:>5.1f} "
                                      f"${result['avg_win']:>7.2f} ${result['avg_loss']:>7.2f} {result['profit_factor']:>5.2f} "
                                      f"{result['kelly']:>7.1f} {result['return_pct']:>7.1f} {result['trades_per_day']:>6.1f}")
    
    print()
    print("=" * 80)
    
    if best and best['kelly'] > 0:
        print("BEST RESULT:")
        print(f"  Pair: {best['pair']}")
        print(f"  Parameters: LB={best['params'][0]}, Entry={best['params'][1]}, "
              f"Exit={best['params'][2]}, Stop={best['params'][3]}")
        print(f"  Trades: {best['trades']}")
        print(f"  Win Rate: {best['win_rate']:.1f}%")
        print(f"  Avg Win: ${best['avg_win']:.2f}")
        print(f"  Avg Loss: ${best['avg_loss']:.2f}")
        print(f"  Profit Factor: {best['profit_factor']:.2f}")
        print(f"  Kelly Edge: {best['kelly']:.1f}%")
        print(f"  Trades/Day: {best['trades_per_day']:.1f}")
        
        # Monte Carlo
        print()
        print("MONTE CARLO SIMULATION (1000 runs):")
        
        n_sims = 1000
        final_capitals = []
        
        for _ in range(n_sims):
            capital = 100.0
            for _ in range(best['trades']):
                if np.random.random() < best['win_rate'] / 100:
                    capital += best['avg_win']
                else:
                    capital -= best['avg_loss']
            final_capitals.append(max(0, capital))
        
        final_capitals = np.array(final_capitals)
        
        print(f"  5th percentile: ${np.percentile(final_capitals, 5):.2f}")
        print(f"  50th percentile: ${np.percentile(final_capitals, 50):.2f}")
        print(f"  95th percentile: ${np.percentile(final_capitals, 95):.2f}")
    else:
        print("No positive Kelly edge found!")

if __name__ == '__main__':
    main()

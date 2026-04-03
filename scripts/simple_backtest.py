#!/usr/bin/env python3
"""
Simple Backtest with Spread Costs - EURUSD only using self-spread
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pandas as pd
import numpy as np

def load_eurusd_h1():
    """Load EURUSD H1 data"""
    base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ohlcv_dir = os.path.join(base, 'data/EURUSD/ohlcv')
    files = sorted([f for f in os.listdir(ohlcv_dir) if f.startswith('EURUSD-H1')])
    
    dfs = []
    for f in files:
        df = pd.read_csv(os.path.join(ohlcv_dir, f), parse_dates=['datetime'])
        df.set_index('datetime', inplace=True)
        dfs.append(df)
    
    return pd.concat(dfs).sort_index()

def backtest_mean_reversion(df, lookback, entry, exit_thresh, stop_loss, spread_pips):
    """
    Simple mean reversion backtest on EURUSD with spread costs
    Uses price deviation from moving average
    """
    close = df['close']
    
    # Calculate z-score of price from moving average
    ma = close.rolling(lookback).mean()
    std = close.rolling(lookback).std()
    zscore = (close - ma) / std
    
    # Trading variables
    position = 0
    entry_price = 0
    trades = []
    
    for i in range(lookback + 1, len(df)):
        z = zscore.iloc[i]
        price = close.iloc[i]
        
        if pd.isna(z):
            continue
        
        if position == 1:
            # Long position, expect price to rise back to mean
            pnl_pips = (price - entry_price) / entry_price * 10000
            
            if z > -exit_thresh:
                trades.append(pnl_pips - spread_pips)
                position = 0
            elif z < -stop_loss:
                trades.append(pnl_pips - spread_pips)
                position = 0
                
        elif position == -1:
            # Short position, expect price to fall back to mean
            pnl_pips = -(price - entry_price) / entry_price * 10000
            
            if z < exit_thresh:
                trades.append(pnl_pips - spread_pips)
                position = 0
            elif z > stop_loss:
                trades.append(pnl_pips - spread_pips)
                position = 0
        
        # Entry logic
        if position == 0:
            if z < -entry:
                position = 1
                entry_price = price
            elif z > entry:
                position = -1
                entry_price = price
    
    if not trades or len(trades) < 10:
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
    
    return {
        'trades': len(trades),
        'win_rate': wr,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': pf,
        'kelly': kelly * 100,
        'total_pips': sum(trades),
        'pips_per_trade': np.mean(trades)
    }

def main():
    print("=" * 80)
    print("BACKTEST WITH SPREAD COSTS")
    print("EUR/USD Mean Reversion with 1 pip spread")
    print("=" * 80)
    print()
    
    # Load data
    df = load_eurusd_h1()
    print(f"Loaded {len(df)} H1 bars")
    print(f"Date range: {df.index[0]} to {df.index[-1]}")
    print()
    
    # Test different parameters
    test_params = [
        (10, 1.5, 0.5, 2.0),
        (15, 1.5, 0.5, 2.0),
        (20, 2.0, 0.5, 2.5),
        (20, 2.0, 1.0, 3.0),
        (30, 2.0, 0.5, 2.5),
        (30, 2.5, 0.5, 2.0),
    ]
    
    print(f"{'LB':>3} {'E':>4} {'Ex':>4} {'S':>4} {'Trades':>6} {'WR%':>5} {'AvgW':>7} {'AvgL':>7} {'PF':>5} {'Kelly':>6} {'Pips':>7}")
    print("-" * 75)
    
    for lookback, entry, ext, stop in test_params:
        result = backtest_mean_reversion(df, lookback, entry, ext, stop, 1.0)
        
        if result:
            print(f"{lookback:>3} {entry:>4.1f} {ext:>4.1f} {stop:>4.1f} {result['trades']:>6} "
                  f"{result['win_rate']:>5.1f} {result['avg_win']:>7.2f} {result['avg_loss']:>7.2f} "
                  f"{result['profit_factor']:>5.2f} {result['kelly']:>+6.1f} {result['total_pips']:>+7.0f}")

if __name__ == '__main__':
    main()

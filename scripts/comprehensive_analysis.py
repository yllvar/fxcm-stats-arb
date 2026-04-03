#!/usr/bin/env python3
"""
Comprehensive Trend Following Analysis
Tests all 25 downloaded pairs
"""

import pandas as pd
import numpy as np
import os
from pathlib import Path

# FXCM typical spreads (pips)
SPREADS = {
    'EURUSD': 1.0, 'GBPUSD': 1.3, 'USDJPY': 1.2, 'USDCHF': 1.5,
    'AUDUSD': 1.2, 'NZDUSD': 1.5, 'USDCAD': 1.5,
    'EURJPY': 1.5, 'GBPJPY': 2.5, 'EURGBP': 1.5,
    'EURAUD': 2.0, 'EURCAD': 2.0, 'EURCHF': 2.0,
    'GBPAUD': 3.0, 'GBPCAD': 3.0, 'GBPCHF': 3.0,
    'AUDJPY': 1.5, 'AUDCAD': 2.0, 'AUDCHF': 2.5, 'AUDNZD': 2.5,
    'NZDJPY': 2.0, 'NZDCAD': 2.5, 'NZDCHF': 2.5,
    'CADJPY': 2.0, 'CHFJPY': 2.0,
}

def load_pair(pair):
    """Load H1 data for a pair"""
    filepath = f"../data/{pair}/{pair}-H1.csv"
    if not os.path.exists(filepath):
        return None
    
    df = pd.read_csv(filepath, sep='\t', header=None,
                     names=['datetime', 'open', 'high', 'low', 'close', 'volume'],
                     parse_dates=['datetime'])
    df.set_index('datetime', inplace=True)
    return df

def backtest_trend(df, ma_period, entry_break, trailing_stop_pct, spread_pips):
    """Trend following backtest"""
    close = df['close']
    ma = close.rolling(ma_period).mean()
    
    position = 0
    entry_price = 0
    highest_price = 0
    lowest_price = 0
    trades = []
    
    for i in range(ma_period + 1, len(df)):
        price = close.iloc[i]
        current_ma = ma.iloc[i]
        
        if pd.isna(current_ma):
            continue
        
        if position == 1:
            highest_price = max(highest_price, price)
            trailing_stop = highest_price * (1 - trailing_stop_pct)
            
            if price < current_ma or price < trailing_stop:
                pnl = (price - entry_price) / entry_price * 10000
                trades.append(pnl - spread_pips)
                position = 0
        
        elif position == -1:
            lowest_price = min(lowest_price, price)
            trailing_stop = lowest_price * (1 + trailing_stop_pct)
            
            if price > current_ma or price > trailing_stop:
                pnl = -(price - entry_price) / entry_price * 10000
                trades.append(pnl - spread_pips)
                position = 0
        
        if position == 0:
            if price > current_ma * (1 + entry_break):
                position = 1
                entry_price = price
                highest_price = price
            elif price < current_ma * (1 - entry_break):
                position = -1
                entry_price = price
                lowest_price = price
    
    if len(trades) < 10:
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
    
    return {
        'trades': len(trades),
        'win_rate': wr,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': pf,
        'kelly': kelly * 100,
        'total_pips': sum(trades)
    }

def main():
    print("=" * 100)
    print("COMPREHENSIVE TREND FOLLOWING ANALYSIS")
    print("Testing all 25 pairs with best configurations")
    print("=" * 100)
    print()
    
    # Best configurations from previous analysis
    configs = [
        (120, 0.005, 0.020),  # Best for USDJPY
        (100, 0.005, 0.020),
        (150, 0.005, 0.020),
        (80, 0.003, 0.015),   # Faster
    ]
    
    # Get all pairs
    pairs = sorted([d for d in os.listdir('../data') 
                   if os.path.isdir(f'../data/{d}') 
                   and os.path.exists(f'../data/{d}/{d}-H1.csv')])
    
    print(f"Testing {len(pairs)} pairs with {len(configs)} configurations")
    print()
    
    # Test each pair
    results = []
    
    for pair in pairs:
        df = load_pair(pair)
        if df is None:
            continue
        
        spread = SPREADS.get(pair, 2.0)
        
        for ma, brk, trail in configs:
            result = backtest_trend(df, ma, brk, trail, spread)
            if result:
                results.append({
                    'pair': pair,
                    'ma': ma,
                    'break': brk,
                    'trail': trail,
                    **result
                })
    
    # Sort by Kelly
    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values('kelly', ascending=False)
    
    # Show results
    print(f"{'Pair':<12} {'MA':>3} {'Break':>6} {'Trail':>6} {'Trades':>6} {'WR%':>5} {'AvgW':>7} {'AvgL':>7} {'PF':>5} {'Kelly':>6} {'Pips':>8}")
    print("-" * 90)
    
    for _, row in results_df.head(30).iterrows():
        marker = '✓' if row['kelly'] > 0 else ' '
        print(f"{row['pair']:<12} {row['ma']:>3} {row['break']:>6.3f} {row['trail']:>6.3f} "
              f"{row['trades']:>6} {row['win_rate']:>5.1f} {row['avg_win']:>7.2f} {row['avg_loss']:>7.2f} "
              f"{row['profit_factor']:>5.2f} {row['kelly']:>+6.1f} {row['total_pips']:>+8.0f} {marker}")
    
    # Summary
    profitable = results_df[results_df['kelly'] > 0]
    print()
    print("=" * 90)
    print(f"PROFITABLE CONFIGURATIONS: {len(profitable)}")
    print("=" * 90)
    
    if len(profitable) > 0:
        print()
        for _, row in profitable.iterrows():
            print(f"  {row['pair']}: Kelly={row['kelly']:+.1f}%, PF={row['profit_factor']:.2f}, "
                  f"WR={row['win_rate']:.1f}%, Pips={row['total_pips']:+.0f}")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Grid Search: Optimal Parameters for GBP/USD vs USD/JPY

Tests different entry/exit thresholds for the higher volatility pair.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pandas as pd
import numpy as np
from itertools import product

# Configuration
INITIAL_CAPITAL = 10000.0
POSITION_SIZE_PCT = 0.10
LOOKBACK = 20
SPREAD_COST = 1.3 / 10000

def load_data():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    gbpusd = pd.read_csv(os.path.join(base_dir, 'data/GBPUSD/ohlcv/GBPUSD-H1-COMBINED.csv'), parse_dates=['datetime'])
    usdjpy = pd.read_csv(os.path.join(base_dir, 'data/USDJPY/ohlcv/USDJPY-H1-COMBINED.csv'), parse_dates=['datetime'])
    gbpusd.set_index('datetime', inplace=True)
    usdjpy.set_index('datetime', inplace=True)
    return pd.DataFrame({'GBPUSD': gbpusd['close'], 'USDJPY': usdjpy['close']}).dropna()

def run_backtest(df, entry_threshold, exit_threshold, stop_loss, lookback=LOOKBACK):
    capital = INITIAL_CAPITAL
    position = 0
    entry_p1 = entry_p2 = 0
    trades = []
    
    df = df.copy()
    df['ret1'] = df['GBPUSD'].pct_change()
    df['ret2'] = df['USDJPY'].pct_change()
    df['spread'] = df['ret1'] - df['ret2']
    df['spread_mean'] = df['spread'].rolling(lookback).mean()
    df['spread_std'] = df['spread'].rolling(lookback).std()
    df['zscore'] = (df['spread'] - df['spread_mean']) / df['spread_std']
    
    for i in range(lookback + 1, len(df)):
        row = df.iloc[i]
        zscore = row['zscore']
        if pd.isna(zscore):
            continue
        
        # Exits
        if position == 1:
            pnl = ((row['GBPUSD'] - entry_p1) / entry_p1 - (row['USDJPY'] - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
            pnl -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2
            if zscore > -exit_threshold:
                trades.append({'pnl': pnl, 'type': 'target'})
                capital += pnl
                position = 0
            elif zscore < -stop_loss:
                trades.append({'pnl': pnl, 'type': 'stop'})
                capital += pnl
                position = 0
        elif position == -1:
            pnl = (-(row['GBPUSD'] - entry_p1) / entry_p1 + (row['USDJPY'] - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
            pnl -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2
            if zscore < exit_threshold:
                trades.append({'pnl': pnl, 'type': 'target'})
                capital += pnl
                position = 0
            elif zscore > stop_loss:
                trades.append({'pnl': pnl, 'type': 'stop'})
                capital += pnl
                position = 0
        
        # Entry
        if position == 0:
            if zscore < -entry_threshold:
                position = 1
                entry_p1, entry_p2 = row['GBPUSD'], row['USDJPY']
                capital -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2
            elif zscore > entry_threshold:
                position = -1
                entry_p1, entry_p2 = row['GBPUSD'], row['USDJPY']
                capital -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2
    
    if position != 0:
        last = df.iloc[-1]
        if position == 1:
            pnl = ((last['GBPUSD'] - entry_p1) / entry_p1 - (last['USDJPY'] - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
        else:
            pnl = (-(last['GBPUSD'] - entry_p1) / entry_p1 + (last['USDJPY'] - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
        capital += pnl
        trades.append({'pnl': pnl, 'type': 'end'})
    
    winning = [t for t in trades if t['pnl'] > 0]
    losing = [t for t in trades if t['pnl'] < 0]
    
    if len(trades) == 0:
        return None
    
    win_rate = len(winning) / len(trades) * 100
    avg_win = np.mean([t['pnl'] for t in winning]) if winning else 0
    avg_loss = np.mean([abs(t['pnl']) for t in losing]) if losing else 0
    profit_factor = sum(t['pnl'] for t in winning) / abs(sum(t['pnl'] for t in losing)) if losing else float('inf')
    total_return = (capital - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    
    kelly = ((win_rate/100) * (avg_win/avg_loss) - (1 - win_rate/100)) / (avg_win/avg_loss) if avg_loss > 0 else 0
    
    return {
        'trades': len(trades),
        'win_rate': win_rate,
        'profit_factor': profit_factor,
        'total_return': total_return,
        'kelly': kelly * 100,
        'avg_win': avg_win,
        'avg_loss': avg_loss
    }

def main():
    print("=" * 80)
    print("GRID SEARCH: GBP/USD vs USD/JPY OPTIMIZATION")
    print("=" * 80)
    
    df = load_data().iloc[-5000:]
    print(f"\nData: {df.index[0]} to {df.index[-1]} ({len(df)} bars)")
    print()
    
    # Parameter ranges
    entries = [1.5, 2.0, 2.5, 3.0, 3.5]
    exits = [0.2, 0.4, 0.6, 0.8, 1.0]
    stops = [2.5, 3.0, 3.5, 4.0, 4.5]
    
    results = []
    
    print("Testing", len(entries) * len(exits) * len(stops), "parameter combinations...")
    
    for entry, exit_th, stop in product(entries, exits, stops):
        if exit_th >= entry:  # Skip invalid combinations
            continue
        
        result = run_backtest(df, entry, exit_th, stop)
        if result:
            results.append({
                'entry': entry,
                'exit': exit_th,
                'stop': stop,
                **result
            })
    
    # Sort by profit factor
    results_df = pd.DataFrame(results)
    results_df = results_df.sort_values('profit_factor', ascending=False)
    
    print("\n" + "=" * 80)
    print("TOP 10 PARAMETER SETS")
    print("=" * 80)
    print()
    
    print(f"{'Entry':>6} {'Exit':>6} {'Stop':>6} {'Trades':>8} {'Win%':>7} {'PF':>7} {'Return%':>9} {'Kelly':>7}")
    print("-" * 62)
    
    for _, row in results_df.head(10).iterrows():
        print(f"{row['entry']:>6.1f} {row['exit']:>6.1f} {row['stop']:>6.1f} {int(row['trades']):>8} "f"{row['win_rate']:>7.1f} {row['profit_factor']:>7.2f} {row['total_return']:>+9.2f} {row['kelly']:>+7.1f}")
    
    print()
    print("=" * 80)
    print("BEST PARAMETERS")
    print("=" * 80)
    print()
    
    best = results_df.iloc[0]
    print(f"Entry Threshold: {best['entry']:.1f}")
    print(f"Exit Threshold:  {best['exit']:.1f}")
    print(f"Stop Loss:       {best['stop']:.1f}")
    print(f"Win Rate:        {best['win_rate']:.1f}%")
    print(f"Profit Factor:   {best['profit_factor']:.2f}")
    print(f"Total Return:    {best['total_return']:+.2f}%")
    print(f"Kelly Edge:      {best['kelly']:+.1f}%")
    
    # Check if profitable
    if best['profit_factor'] >= 1.0 and best['kelly'] > 0:
        print("\n✅ PROFITABLE: Ready for production")
    elif best['profit_factor'] >= 0.9:
        print("\n⚠️ MARGINAL: Close to breakeven")
    else:
        print("\n❌ UNPROFITABLE: Not viable")
    
    print("\n" + "=" * 80)

if __name__ == '__main__':
    main()
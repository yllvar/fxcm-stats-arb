#!/usr/bin/env python3
"""
Backtest: GBP/USD vs USD/JPY Statistical Arbitrage

Compares against EUR/USD vs GBP/USD baseline.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pandas as pd
import numpy as np
from datetime import datetime

# Configuration
INITIAL_CAPITAL = 10000.0
POSITION_SIZE_PCT = 0.10  # 10% for fair comparison
LOOKBACK = 20
ENTRY_THRESHOLD = 2.0
EXIT_THRESHOLD = 0.2
STOP_LOSS = 3.0
SPREAD_COST = 1.3 / 10000  # 1.3 pips per pair

def load_data():
    """Load forex data"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    gbpusd = pd.read_csv(os.path.join(base_dir, 'data/GBPUSD/ohlcv/GBPUSD-H1-COMBINED.csv'), parse_dates=['datetime'])
    usdjpy = pd.read_csv(os.path.join(base_dir, 'data/USDJPY/ohlcv/USDJPY-H1-COMBINED.csv'), parse_dates=['datetime'])
    eurusd = pd.read_csv(os.path.join(base_dir, 'data/EURUSD/ohlcv/EURUSD-H1-COMBINED.csv'), parse_dates=['datetime'])
    
    gbpusd.set_index('datetime', inplace=True)
    usdjpy.set_index('datetime', inplace=True)
    eurusd.set_index('datetime', inplace=True)
    
    return gbpusd, usdjpy, eurusd

def run_backtest(df, pair1_col, pair2_col, lookback=LOOKBACK):
    """Run statistical arbitrage backtest"""
    
    capital = INITIAL_CAPITAL
    position = 0  # 0=none, 1=long spread, -1=short spread
    entry_p1 = entry_p2 = 0
    trades = []
    equity = [capital]
    
    # Pre-calculate returns
    df = df.copy()
    df['ret1'] = df[pair1_col].pct_change()
    df['ret2'] = df[pair2_col].pct_change()
    df['spread'] = df['ret1'] - df['ret2']
    
    # Rolling stats
    df['spread_mean'] = df['spread'].rolling(lookback).mean()
    df['spread_std'] = df['spread'].rolling(lookback).std()
    df['zscore'] = (df['spread'] - df['spread_mean']) / df['spread_std']
    
    for i in range(lookback + 1, len(df)):
        row = df.iloc[i]
        p1 = row[pair1_col]
        p2 = row[pair2_col]
        zscore = row['zscore']
        
        if pd.isna(zscore):
            continue
        
        # Check exits
        if position == 1:  # Long spread
            pnl = ((p1 - entry_p1) / entry_p1 - (p2 - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
            pnl -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2  # Exit costs
            
            if zscore > -EXIT_THRESHOLD:
                trades.append({'pnl': pnl, 'type': 'target'})
                capital += pnl
                position = 0
            elif zscore < -STOP_LOSS:
                trades.append({'pnl': pnl, 'type': 'stop'})
                capital += pnl
                position = 0
                
        elif position == -1:  # Short spread
            pnl = (-(p1 - entry_p1) / entry_p1 + (p2 - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
            pnl -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2
            
            if zscore < EXIT_THRESHOLD:
                trades.append({'pnl': pnl, 'type': 'target'})
                capital += pnl
                position = 0
            elif zscore > STOP_LOSS:
                trades.append({'pnl': pnl, 'type': 'stop'})
                capital += pnl
                position = 0
        
        # Entry
        if position == 0:
            if zscore < -ENTRY_THRESHOLD:
                position = 1
                entry_p1, entry_p2 = p1, p2
                capital -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2  # Entry costs
            elif zscore > ENTRY_THRESHOLD:
                position = -1
                entry_p1, entry_p2 = p1, p2
                capital -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2
        
        equity.append(capital)
    
    # Close remaining position
    if position != 0:
        last = df.iloc[-1]
        if position == 1:
            pnl = ((last[pair1_col] - entry_p1) / entry_p1 - (last[pair2_col] - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
        else:
            pnl = (-(last[pair1_col] - entry_p1) / entry_p1 + (last[pair2_col] - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
        capital += pnl
        trades.append({'pnl': pnl, 'type': 'end'})
    
    # Metrics
    winning = [t for t in trades if t['pnl'] > 0]
    losing = [t for t in trades if t['pnl'] < 0]
    
    win_rate = len(winning) / len(trades) * 100 if trades else 0
    avg_win = np.mean([t['pnl'] for t in winning]) if winning else 0
    avg_loss = np.mean([abs(t['pnl']) for t in losing]) if losing else 0
    gross_profit = sum(t['pnl'] for t in winning)
    gross_loss = abs(sum(t['pnl'] for t in losing))
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
    total_return = (capital - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    
    equity_arr = np.array(equity)
    peak = np.maximum.accumulate(equity_arr)
    max_dd = np.max((peak - equity_arr) / peak) * 100
    
    kelly = ((win_rate/100) * (avg_win/avg_loss) - (1 - win_rate/100)) / (avg_win/avg_loss) if avg_loss > 0 else 0
    
    return {
        'trades': len(trades),
        'win_rate': win_rate,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': profit_factor,
        'total_return': total_return,
        'max_dd': max_dd,
        'kelly': kelly * 100,
        'final_capital': capital,
        'gross_profit': gross_profit,
        'gross_loss': gross_loss
    }

def main():
    print("=" * 80)
    print("BACKTEST COMPARISON: GBP/USD vs USD/JPY vs EUR/USD vs GBP/USD")
    print("=" * 80)
    
    gbpusd, usdjpy, eurusd = load_data()
    
    # Create datasets
    df_new = pd.DataFrame({
        'GBPUSD': gbpusd['close'],
        'USDJPY': usdjpy['close']
    }).dropna()
    
    df_baseline = pd.DataFrame({
        'EURUSD': eurusd['close'],
        'GBPUSD': gbpusd['close']
    }).dropna()
    
    # Use last 5000 bars
    df_new = df_new.iloc[-5000:]
    df_baseline = df_baseline.iloc[-5000:]
    
    print(f"\nData: {df_new.index[0]} to {df_new.index[-1]} ({len(df_new)} bars)")
    print()
    
    # Run backtests
    print("Testing GBP/USD vs USD/JPY...")
    results_new = run_backtest(df_new, 'GBPUSD', 'USDJPY')
    
    print("Testing EUR/USD vs GBP/USD (baseline)...")
    results_baseline = run_backtest(df_baseline, 'EURUSD', 'GBPUSD')
    
    # Results
    print("\n" + "=" * 80)
    print("RESULTS")
    print("=" * 80)
    print()
    
    print(f"{'Metric':<25} {'GBPUSD-USDJPY':>18} {'EURUSD-GBPUSD':>18} {'Improvement':>15}")
    print("-" * 76)
    
    metrics = [
        ('Trades', 'trades', 'd'),
        ('Win Rate %', 'win_rate', '.1f'),
        ('Avg Win $', 'avg_win', '.2f'),
        ('Avg Loss $', 'avg_loss', '.2f'),
        ('Profit Factor', 'profit_factor', '.2f'),
        ('Return %', 'total_return', '.2f'),
        ('Max DD %', 'max_dd', '.1f'),
        ('Kelly %', 'kelly', '.1f'),
    ]
    
    for name, key, fmt in metrics:
        new_val = results_new[key]
        base_val = results_baseline[key]
        
        if fmt == 'd':
            diff = new_val - base_val
            print(f"{name:<25} {new_val:>18d} {base_val:>18d} {diff:>+15d}")
        else:
            diff_pct = (new_val - base_val) / abs(base_val) * 100 if base_val != 0 else 0
            print(f"{name:<25} {new_val:>18{fmt}} {base_val:>18{fmt}} {diff_pct:>+14.1f}%")
    
    print()
    print("=" * 80)
    print("VERDICT")
    print("=" * 80)
    print()
    
    if results_new['profit_factor'] > results_baseline['profit_factor'] * 1.2:
        print("✅ SUPERIOR: GBP/USD vs USD/JPY is significantly better")
        print(f"   Profit Factor: {results_new['profit_factor']:.2f} vs {results_baseline['profit_factor']:.2f}")
        print(f"   Return: {results_new['total_return']:.2f}% vs {results_baseline['total_return']:.2f}%")
        print(f"   Kelly Edge: {results_new['kelly']:.1f}% vs {results_baseline['kelly']:.1f}%")
        print("   → RECOMMENDED for production")
    elif results_new['profit_factor'] > results_baseline['profit_factor']:
        print("⚠️ MARGINAL: Slight improvement")
        print("   → More testing needed")
    else:
        print("❌ INFERIOR: Stick with baseline")
    
    print("\n" + "=" * 80)

if __name__ == '__main__':
    main()
#!/usr/bin/env python3
"""
Final Comparison: Optimized Parameters for Both Pairs

Tests both strategies with their optimal parameters.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pandas as pd
import numpy as np

INITIAL_CAPITAL = 10000.0
POSITION_SIZE_PCT = 0.10
SPREAD_COST = 1.3 / 10000

def load_all_data():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    gbpusd = pd.read_csv(os.path.join(base_dir, 'data/GBPUSD/ohlcv/GBPUSD-H1-COMBINED.csv'), parse_dates=['datetime'])
    usdjpy = pd.read_csv(os.path.join(base_dir, 'data/USDJPY/ohlcv/USDJPY-H1-COMBINED.csv'), parse_dates=['datetime'])
    eurusd = pd.read_csv(os.path.join(base_dir, 'data/EURUSD/ohlcv/EURUSD-H1-COMBINED.csv'), parse_dates=['datetime'])
    
    gbpusd.set_index('datetime', inplace=True)
    usdjpy.set_index('datetime', inplace=True)
    eurusd.set_index('datetime', inplace=True)
    
    return gbpusd, usdjpy, eurusd

def run_backtest(df, pair1_col, pair2_col, entry_th, exit_th, stop_loss, lookback=20):
    capital = INITIAL_CAPITAL
    position = 0
    entry_p1 = entry_p2 = 0
    trades = []
    equity = [capital]
    
    df = df.copy()
    df['ret1'] = df[pair1_col].pct_change()
    df['ret2'] = df[pair2_col].pct_change()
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
            pnl = ((row[pair1_col] - entry_p1) / entry_p1 - (row[pair2_col] - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
            pnl -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2
            if zscore > -exit_th:
                trades.append({'pnl': pnl, 'type': 'target', 'z': zscore})
                capital += pnl
                position = 0
            elif zscore < -stop_loss:
                trades.append({'pnl': pnl, 'type': 'stop', 'z': zscore})
                capital += pnl
                position = 0
        elif position == -1:
            pnl = (-(row[pair1_col] - entry_p1) / entry_p1 + (row[pair2_col] - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
            pnl -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2
            if zscore < exit_th:
                trades.append({'pnl': pnl, 'type': 'target', 'z': zscore})
                capital += pnl
                position = 0
            elif zscore > stop_loss:
                trades.append({'pnl': pnl, 'type': 'stop', 'z': zscore})
                capital += pnl
                position = 0
        
        # Entry
        if position == 0:
            if zscore < -entry_th:
                position = 1
                entry_p1, entry_p2 = row[pair1_col], row[pair2_col]
                capital -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2
            elif zscore > entry_th:
                position = -1
                entry_p1, entry_p2 = row[pair1_col], row[pair2_col]
                capital -= SPREAD_COST * capital * POSITION_SIZE_PCT * 2
        
        equity.append(capital)
    
    # Close remaining
    if position != 0:
        last = df.iloc[-1]
        if position == 1:
            pnl = ((last[pair1_col] - entry_p1) / entry_p1 - (last[pair2_col] - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
        else:
            pnl = (-(last[pair1_col] - entry_p1) / entry_p1 + (last[pair2_col] - entry_p2) / entry_p2) * capital * POSITION_SIZE_PCT
        capital += pnl
        trades.append({'pnl': pnl, 'type': 'end'})
    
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
    
    # Per-trade stats
    avg_trade = np.mean([t['pnl'] for t in trades]) if trades else 0
    std_trade = np.std([t['pnl'] for t in trades]) if trades else 0
    
    return {
        'trades': len(trades),
        'win_rate': win_rate,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'profit_factor': profit_factor,
        'total_return': total_return,
        'max_dd': max_dd,
        'kelly': kelly * 100,
        'avg_trade': avg_trade,
        'std_trade': std_trade,
        'final_capital': capital,
        'equity': equity
    }

def main():
    print("=" * 80)
    print("FINAL COMPARISON: OPTIMIZED STRATEGIES")
    print("=" * 80)
    
    gbpusd, usdjpy, eurusd = load_all_data()
    
    # Create datasets
    df_new = pd.DataFrame({'GBPUSD': gbpusd['close'], 'USDJPY': usdjpy['close']}).dropna().iloc[-5000:]
    df_baseline = pd.DataFrame({'EURUSD': eurusd['close'], 'GBPUSD': gbpusd['close']}).dropna().iloc[-5000:]
    
    print(f"\nData: {df_new.index[0]} to {df_new.index[-1]}")
    print()
    
    # Run with optimal parameters
    print("Strategy 1: EUR/USD vs GBP/USD (optimal: entry=2.0, exit=0.2, stop=3.0)")
    results_baseline = run_backtest(df_baseline, 'EURUSD', 'GBPUSD', entry_th=2.0, exit_th=0.2, stop_loss=3.0)
    
    print("Strategy 2: GBP/USD vs USD/JPY (optimal: entry=3.0, exit=1.0, stop=4.0)")
    results_new = run_backtest(df_new, 'GBPUSD', 'USDJPY', entry_th=3.0, exit_th=1.0, stop_loss=4.0)
    
    # Results
    print("\n" + "=" * 80)
    print("METRICS COMPARISON")
    print("=" * 80)
    print()
    
    print(f"{'Metric':<25} {'EUR/USD-GBP/USD':>18} {'GBP/USD-USD/JPY':>18} {'Winner':>12}")
    print("-" * 73)
    
    comparisons = [
        ('Trades', 'trades', 'd', 'higher'),
        ('Win Rate %', 'win_rate', '.1f', 'higher'),
        ('Avg Win $', 'avg_win', '.3f', 'higher'),
        ('Avg Loss $', 'avg_loss', '.3f', 'lower'),
        ('Profit Factor', 'profit_factor', '.2f', 'higher'),
        ('Return %', 'total_return', '.2f', 'higher'),
        ('Max DD %', 'max_dd', '.2f', 'lower'),
        ('Kelly %', 'kelly', '.1f', 'higher'),
        ('Avg Trade $', 'avg_trade', '.3f', 'higher'),
    ]
    
    baseline_wins = 0
    new_wins = 0
    
    for name, key, fmt, criteria in comparisons:
        baseline_val = results_baseline[key]
        new_val = results_new[key]
        
        if criteria == 'higher':
            winner = 'NEW' if new_val > baseline_val else 'BASELINE'
            if new_val > baseline_val:
                new_wins += 1
            else:
                baseline_wins += 1
        else:
            winner = 'NEW' if new_val < baseline_val else 'BASELINE'
            if new_val < baseline_val:
                new_wins += 1
            else:
                baseline_wins += 1
        
        if fmt == 'd':
            print(f"{name:<25} {int(baseline_val):>18} {int(new_val):>18} {winner:>12}")
        else:
            print(f"{name:<25} {baseline_val:>{18}{fmt}} {new_val:>{18}{fmt}} {winner:>12}")
    
    print()
    print("=" * 80)
    print("OVERALL VERDICT")
    print("=" * 80)
    print()
    
    print(f"Baseline wins: {baseline_wins} categories")
    print(f"NEW wins: {new_wins} categories")
    print()
    
    # Calculate Sharpe-like ratio (return / volatility)
    baseline_sharpe = results_baseline['total_return'] / results_baseline['std_trade'] if results_baseline['std_trade'] > 0 else 0
    new_sharpe = results_new['total_return'] / results_new['std_trade'] if results_new['std_trade'] > 0 else 0
    
    print(f"Risk-adjusted performance:")
    print(f"  Baseline return/vol: {baseline_sharpe:.2f}")
    print(f"  NEW return/vol:       {new_sharpe:.2f}")
    print()
    
    if new_wins > baseline_wins and results_new['profit_factor'] >= results_baseline['profit_factor']:
        print("✅ GBP/USD-USD/JPY is RECOMMENDED")
        print(f"   Better win rate: {results_new['win_rate']:.1f}% vs {results_baseline['win_rate']:.1f}%")
        print(f"   Kelly edge: {results_new['kelly']:+.1f}% vs {results_baseline['kelly']:+.1f}%")
    elif results_new['kelly'] > results_baseline['kelly']:
        print("⚠️ MIXED: GBP/USD-USD/JPY has better Kelly but fewer trades")
        print(f"   Consider for risk-adjusted positions")
    else:
        print("❌ BASELINE (EUR/USD-GBP/USD) is better")
    
    print("\n" + "=" * 80)

if __name__ == '__main__':
    main()
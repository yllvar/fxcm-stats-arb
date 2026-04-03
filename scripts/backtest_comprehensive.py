#!/usr/bin/env python
"""
Comprehensive Backtest: Test different configurations

Tests:
1. Baseline (no improvements)
2. Min holding only
3. Entry confirmation only
4. Both combined
5. With different confirmation bar counts
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pandas as pd
import numpy as np
from datetime import datetime
import logging

logging.basicConfig(level=logging.WARNING)  # Reduce noise
logger = logging.getLogger(__name__)


def load_data(max_bars: int = 5000) -> tuple:
    """Load EUR/USD and GBP/USD data"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, 'data')
    
    eurusd = pd.read_csv(os.path.join(data_dir, 'EURUSD/ohlcv/EURUSD-H1-COMBINED.csv'), parse_dates=['datetime'])
    gbpusd = pd.read_csv(os.path.join(data_dir, 'GBPUSD/ohlcv/GBPUSD-H1-COMBINED.csv'), parse_dates=['datetime'])
    
    eurusd.set_index('datetime', inplace=True)
    gbpusd.set_index('datetime', inplace=True)
    
    if len(eurusd) > max_bars:
        eurusd = eurusd.iloc[-max_bars:]
    if len(gbpusd) > max_bars:
        gbpusd = gbpusd.iloc[-max_bars:]
    
    return eurusd, gbpusd


def calculate_indicators(eurusd: pd.DataFrame, gbpusd: pd.DataFrame, lookback: int = 15) -> pd.DataFrame:
    """Calculate trading indicators"""
    df = pd.DataFrame({
        'eurusd_close': eurusd['close'],
        'gbpusd_close': gbpusd['close']
    }).dropna()
    
    df['eurusd_return'] = df['eurusd_close'].pct_change()
    df['gbpusd_return'] = df['gbpusd_close'].pct_change()
    df['spread'] = df['eurusd_return'] - df['gbpusd_return']
    df['spread_mean'] = df['spread'].rolling(lookback).mean()
    df['spread_std'] = df['spread'].rolling(lookback).std()
    df['zscore'] = (df['spread'] - df['spread_mean']) / df['spread_std']
    df['correlation'] = df['eurusd_return'].rolling(lookback).corr(df['gbpusd_return'])
    
    return df.dropna()


def run_backtest(df: pd.DataFrame, config: dict) -> dict:
    """Run backtest with given configuration"""
    
    initial_capital = 10000
    capital = initial_capital
    peak_capital = capital
    positions = []
    trades = []
    equity_curve = [capital]
    
    # Config parameters
    entry_threshold = config.get('entry_threshold', 2.5)
    exit_threshold = config.get('exit_threshold', 0.8)
    stop_loss = config.get('stop_loss', 3.2)
    min_correlation = config.get('min_correlation', 0.65)
    entry_confirmation = config.get('entry_confirmation', 0)
    min_holding = config.get('min_holding', 0)
    use_trailing_stop = config.get('use_trailing_stop', False)
    position_size_pct = config.get('position_size_pct', 0.10)
    
    spread_cost = 1.3 / 10000  # 1.3 pips total cost (spread + slippage)
    
    extreme_bars = 0
    
    for i in range(1, len(df)):
        row = df.iloc[i]
        timestamp = df.index[i]
        zscore = row['zscore']
        correlation = row['correlation']
        
        if np.isnan(correlation) or correlation < min_correlation:
            continue
        
        # Track extreme bars for confirmation
        if abs(zscore) > entry_threshold:
            extreme_bars += 1
        else:
            extreme_bars = 0
        
        # Check exits first
        for pos in positions[:]:
            bars_held = i - pos['entry_bar']
            
            # Min holding check
            if bars_held < min_holding:
                continue
            
            should_exit = False
            exit_reason = ""
            
            # Update trailing stop
            if use_trailing_stop:
                if pos['direction'] == 1:
                    new_stop = zscore - stop_loss * 0.5
                    pos['trailing_stop'] = max(pos.get('trailing_stop', -999), new_stop)
                else:
                    new_stop = zscore + stop_loss * 0.5
                    pos['trailing_stop'] = min(pos.get('trailing_stop', 999), new_stop)
            
            # Exit conditions
            if pos['direction'] == 1:  # Long
                if zscore > -exit_threshold:
                    should_exit = True
                    exit_reason = "Take profit"
                elif zscore < -stop_loss:
                    should_exit = True
                    exit_reason = "Stop loss"
                elif use_trailing_stop and zscore < pos.get('trailing_stop', -999):
                    should_exit = True
                    exit_reason = "Trailing stop"
            else:  # Short
                if zscore < exit_threshold:
                    should_exit = True
                    exit_reason = "Take profit"
                elif zscore > stop_loss:
                    should_exit = True
                    exit_reason = "Stop loss"
                elif use_trailing_stop and zscore > pos.get('trailing_stop', 999):
                    should_exit = True
                    exit_reason = "Trailing stop"
            
            if should_exit:
                eurusd_ret = (row['eurusd_close'] - pos['entry_eurusd']) / pos['entry_eurusd']
                gbpusd_ret = (row['gbpusd_close'] - pos['entry_gbpusd']) / pos['entry_gbpusd']
                
                if pos['direction'] == 1:
                    pnl = (eurusd_ret - gbpusd_ret) * pos['size'] * capital
                else:
                    pnl = (-eurusd_ret + gbpusd_ret) * pos['size'] * capital
                
                pnl -= spread_cost * pos['size'] * capital  # Exit cost
                
                trades.append({
                    'pnl': pnl,
                    'bars_held': bars_held,
                    'exit_reason': exit_reason
                })
                
                capital += pnl
                positions.remove(pos)
        
        # Entry check
        if len(positions) < 2 and extreme_bars >= entry_confirmation and abs(zscore) > entry_threshold:
            direction = 1 if zscore < -entry_threshold else -1
            
            # Kelly-based position sizing (if enabled)
            if len(trades) >= 20 and config.get('use_kelly', False):
                wins = sum(1 for t in trades[-50:] if t['pnl'] > 0)
                win_rate = wins / len(trades[-50:]) if len(trades[-50:]) > 0 else 0.5
                avg_win = np.mean([abs(t['pnl']) for t in trades[-50:] if t['pnl'] > 0]) if wins > 0 else 1
                avg_loss = np.mean([abs(t['pnl']) for t in trades[-50:] if t['pnl'] < 0]) if len(trades) - wins > 0 else 1
                
                b = avg_win / avg_loss if avg_loss > 0 else 1
                kelly = (win_rate * b - (1 - win_rate)) / b
                half_kelly = max(0, kelly * 0.5)
                position_size = min(half_kelly, position_size_pct)
            else:
                position_size = position_size_pct
            
            entry_cost = spread_cost * position_size * capital
            
            positions.append({
                'direction': direction,
                'entry_bar': i,
                'entry_eurusd': row['eurusd_close'],
                'entry_gbpusd': row['gbpusd_close'],
                'size': position_size,
                'trailing_stop': zscore - stop_loss if direction == 1 else zscore + stop_loss
            })
            
            capital -= entry_cost
        
        equity_curve.append(capital)
        if capital > peak_capital:
            peak_capital = capital
    
    # Close remaining positions
    for pos in positions:
        last = df.iloc[-1]
        eurusd_ret = (last['eurusd_close'] - pos['entry_eurusd']) / pos['entry_eurusd']
        gbpusd_ret = (last['gbpusd_close'] - pos['entry_gbpusd']) / pos['entry_gbpusd']
        
        if pos['direction'] == 1:
            pnl = (eurusd_ret - gbpusd_ret) * pos['size'] * capital
        else:
            pnl = (-eurusd_ret + gbpusd_ret) * pos['size'] * capital
        
        capital += pnl
        trades.append({'pnl': pnl, 'bars_held': len(df) - pos['entry_bar'], 'exit_reason': 'End'})
    
    # Calculate metrics
    trades_df = pd.DataFrame(trades) if trades else pd.DataFrame()
    total_trades = len(trades_df)
    
    if total_trades > 0:
        winning = trades_df[trades_df['pnl'] > 0]
        losing = trades_df[trades_df['pnl'] <= 0]
        
        win_rate = len(winning) / total_trades * 100
        gross_profit = winning['pnl'].sum() if len(winning) > 0 else 0
        gross_loss = abs(losing['pnl'].sum()) if len(losing) > 0 else 0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        avg_win = winning['pnl'].mean() if len(winning) > 0 else 0
        avg_loss = losing['pnl'].mean() if len(losing) > 0 else 0
        avg_holding = trades_df['bars_held'].mean()
        min_holding_actual = trades_df['bars_held'].min()
        
        # Win/loss ratio for Kelly
        win_loss_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else 1
        
        # Calculate Kelly
        win_rate_decimal = win_rate / 100
        kelly = (win_rate_decimal * win_loss_ratio - (1 - win_rate_decimal)) / win_loss_ratio if win_loss_ratio > 0 else 0
        half_kelly = max(0, kelly * 0.5)
    else:
        win_rate = 0
        profit_factor = 0
        avg_holding = 0
        min_holding_actual = 0
        win_loss_ratio = 0
        kelly = 0
        half_kelly = 0
        gross_profit = 0
        gross_loss = 0
        avg_win = 0
        avg_loss = 0
    
    equity_array = np.array(equity_curve)
    peak = np.maximum.accumulate(equity_array)
    max_drawdown = np.max((peak - equity_array) / peak) * 100
    
    return {
        'total_trades': total_trades,
        'win_rate': win_rate,
        'profit_factor': profit_factor,
        'final_capital': capital,
        'total_return': (capital / initial_capital - 1) * 100,
        'avg_holding': avg_holding,
        'min_holding': min_holding_actual,
        'max_drawdown': max_drawdown,
        'win_loss_ratio': win_loss_ratio,
        'kelly': kelly * 100,
        'half_kelly': half_kelly * 100,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'gross_profit': gross_profit,
        'gross_loss': gross_loss
    }


def main():
    eurusd, gbpusd = load_data(max_bars=5000)
    df = calculate_indicators(eurusd, gbpusd)
    
    print("="*80)
    print("COMPREHENSIVE BACKTEST COMPARISON")
    print("="*80)
    print(f"Period: {df.index[0]} to {df.index[-1]} ({len(df)} bars)")
    print("="*80)
    
    # Test configurations
    configs = [
        {'name': 'BASELINE (no improvements)', 'entry_confirmation': 0, 'min_holding': 0, 'use_trailing_stop': False, 'use_kelly': False},
        {'name': 'Min Holding Only (3 bars)', 'entry_confirmation': 0, 'min_holding': 3, 'use_trailing_stop': False, 'use_kelly': False},
        {'name': 'Entry Confirm Only (1 bar)', 'entry_confirmation': 1, 'min_holding': 0, 'use_trailing_stop': False, 'use_kelly': False},
        {'name': 'Entry Confirm Only (2 bars)', 'entry_confirmation': 2, 'min_holding': 0, 'use_trailing_stop': False, 'use_kelly': False},
        {'name': 'Both: Confirm 1 + Min Hold 3', 'entry_confirmation': 1, 'min_holding': 3, 'use_trailing_stop': False, 'use_kelly': False},
        {'name': 'Both: Confirm 2 + Min Hold 3', 'entry_confirmation': 2, 'min_holding': 3, 'use_trailing_stop': False, 'use_kelly': False},
        {'name': 'Full: Confirm 1 + Hold 3 + Trail', 'entry_confirmation': 1, 'min_holding': 3, 'use_trailing_stop': True, 'use_kelly': False},
        {'name': 'With Kelly Sizing', 'entry_confirmation': 1, 'min_holding': 3, 'use_trailing_stop': True, 'use_kelly': True},
    ]
    
    results = []
    for config in configs:
        result = run_backtest(df, config)
        result['name'] = config['name']
        results.append(result)
    
    # Print results table
    print(f"\n{'Configuration':<35} {'Trades':<8} {'WinRate':<10} {'ProfitF':<10} {'Return':<10} {'AvgHold':<10} {'MaxDD':<8}")
    print("-"*91)
    
    baseline = results[0]
    for r in results:
        wr_change = f" ({r['win_rate'] - baseline['win_rate']:+.1f}%)" if r['name'] != baseline['name'] else ""
        ret_change = f" ({r['total_return'] - baseline['total_return']:+.2f}%)" if r['name'] != baseline['name'] else ""
        
        print(f"{r['name']:<35} {r['total_trades']:<8} {r['win_rate']:.1f}%{wr_change:<10} {r['profit_factor']:.2f}{'':<6} {r['total_return']:.2f}%{ret_change:<10} {r['avg_holding']:.1f}{'':<5} {r['max_drawdown']:.2f}%")
    
    # Kelly Analysis
    print("\n" + "="*80)
    print("KELLY CRITERION ANALYSIS")
    print("="*80)
    print(f"\n{'Configuration':<35} {'WinRate':<10} {'W/L Ratio':<12} {'Raw Kelly':<12} {'Half Kelly':<12} {'Verdict'}")
    print("-"*95)
    
    for r in results:
        if r['total_trades'] >= 20:
            verdict = "✅ TRADE" if r['half_kelly'] > 0.01 else "⚠️ TOO SMALL" if r['kelly'] > 0 else "❌ NO TRADE"
            print(f"{r['name']:<35} {r['win_rate']:.1f}%{'':<6} {r['win_loss_ratio']:.2f}{'':<8} {r['kelly']:.2f}%{'':<8} {r['half_kelly']:.2f}%{'':<8} {verdict}")
        else:
            print(f"{r['name']:<35} {r['win_rate']:.1f}%{'':<6} (not enough trades)")
    
    # Best configuration analysis
    print("\n" + "="*80)
    print("RECOMMENDATION")
    print("="*80)
    
    # Find best config (excluding baseline)
    best = max(results[1:], key=lambda x: x['total_return'])
    
    print(f"\nBest configuration: {best['name']}")
    print(f"  - Win rate: {best['win_rate']:.1f}% (vs baseline {baseline['win_rate']:.1f}%)")
    print(f"  - Total return: {best['total_return']:.2f}% (vs baseline {baseline['total_return']:.2f}%)")
    print(f"  - Trades: {best['total_trades']} (vs baseline {baseline['total_trades']})")
    print(f"  - Avg holding: {best['avg_holding']:.1f} bars (vs baseline {baseline['avg_holding']:.1f})")
    
    if best['half_kelly'] > 0:
        print(f"\nKelly Analysis:")
        print(f"  - With {best['win_rate']:.1f}% win rate, Kelly recommends {best['half_kelly']:.2f}% position size")
        print(f"  - This is {'profitable' if best['total_return'] > 0 else 'still losing money'}")
    else:
        print(f"\n⚠️ Kelly indicates negative edge - strategy needs more improvement")


if __name__ == '__main__':
    main()

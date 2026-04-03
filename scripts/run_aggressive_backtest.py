#!/usr/bin/env python3
"""
Aggressive Backtest Runner

Runs backtest with 100% position sizing strategy.
Validated through Monte Carlo simulation.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pandas as pd
import numpy as np
from datetime import datetime

# Configuration
INITIAL_CAPITAL = 100.0  # $100 starting capital
POSITION_SIZE_PCT = 1.0   # 100% position sizing
LOOKBACK = 20
ENTRY_THRESHOLD = 2.0
EXIT_THRESHOLD = 0.2
STOP_LOSS = 3.0
MIN_CORRELATION = 0.65
SPREAD_COST = 1.3 / 10000  # 1.3 pips total cost

def load_data():
    """Load EUR/USD and GBP/USD data"""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    eurusd = pd.read_csv(os.path.join(base_dir, 'data/EURUSD/ohlcv/EURUSD-H1-COMBINED.csv'), parse_dates=['datetime'])
    gbpusd = pd.read_csv(os.path.join(base_dir, 'data/GBPUSD/ohlcv/GBPUSD-H1-COMBINED.csv'), parse_dates=['datetime'])
    eurusd.set_index('datetime', inplace=True)
    gbpusd.set_index('datetime', inplace=True)
    return eurusd, gbpusd


def run_aggressive_backtest():
    """Run aggressive 100% position sizing backtest"""
    
    print("=" * 80)
    print("AGGRESSIVE BACKTEST: 100% Position Sizing")
    print("=" * 80)
    print(f"Initial Capital: ${INITIAL_CAPITAL:.2f}")
    print(f"Position Size: {POSITION_SIZE_PCT*100:.0f}% of current capital")
    print(f"Strategy: Lookback={LOOKBACK}, Entry={ENTRY_THRESHOLD}, Exit={EXIT_THRESHOLD}")
    print()
    
    # Load data
    eurusd, gbpusd = load_data()
    
    # Use last 5000 bars
    eurusd = eurusd.iloc[-5000:]
    gbpusd = gbpusd.iloc[-5000:]
    
    print(f"Data: {eurusd.index[0]} to {eurusd.index[-1]} ({len(eurusd)} bars)")
    print()
    
    # Calculate indicators
    df = pd.DataFrame({
        'eurusd': eurusd['close'],
        'gbpusd': gbpusd['close']
    }).dropna()
    
    df['eurusd_ret'] = df['eurusd'].pct_change()
    df['gbpusd_ret'] = df['gbpusd'].pct_change()
    df['spread'] = df['eurusd_ret'] - df['gbpusd_ret']
    df['spread_mean'] = df['spread'].rolling(LOOKBACK).mean()
    df['spread_std'] = df['spread'].rolling(LOOKBACK).std()
    df['zscore'] = (df['spread'] - df['spread_mean']) / df['spread_std']
    df['correlation'] = df['eurusd_ret'].rolling(LOOKBACK).corr(df['gbpusd_ret'])
    df = df.dropna()
    
    print(f"Backtest period: {df.index[0]} to {df.index[-1]} ({len(df)} bars)")
    print()
    
    # Run backtest
    capital = INITIAL_CAPITAL
    peak_capital = capital
    position = 0
    entry_eur = entry_gbp = entry_bar = 0
    trades = []
    equity_curve = [capital]
    
    for i in range(1, len(df)):
        row = df.iloc[i]
        zscore = row['zscore']
        corr = row['correlation']
        
        if np.isnan(corr) or corr < MIN_CORRELATION:
            continue
        
        # Track equity curve
        equity_curve.append(capital)
        if capital > peak_capital:
            peak_capital = capital
        
        # Check exits
        if position == 1:
            pnl = ((row['eurusd'] - entry_eur) / entry_eur - 
                   (row['gbpusd'] - entry_gbp) / entry_gbp) * capital
            if zscore > -EXIT_THRESHOLD:
                pnl -= SPREAD_COST * capital
                trades.append({'pnl': pnl, 'type': 'target'})
                capital += pnl
                position = 0
            elif zscore < -STOP_LOSS:
                pnl -= SPREAD_COST * capital
                trades.append({'pnl': pnl, 'type': 'stop'})
                capital += pnl
                position = 0
                
        elif position == -1:
            pnl = (-(row['eurusd'] - entry_eur) / entry_eur + 
                   (row['gbpusd'] - entry_gbp) / entry_gbp) * capital
            if zscore < EXIT_THRESHOLD:
                pnl -= SPREAD_COST * capital
                trades.append({'pnl': pnl, 'type': 'target'})
                capital += pnl
                position = 0
            elif zscore > STOP_LOSS:
                pnl -= SPREAD_COST * capital
                trades.append({'pnl': pnl, 'type': 'stop'})
                capital += pnl
                position = 0
        
        # Check entries
        if position == 0 and zscore < -ENTRY_THRESHOLD:
            position = 1
            entry_eur, entry_gbp = row['eurusd'], row['gbpusd']
            capital -= SPREAD_COST * capital
        elif position == 0 and zscore > ENTRY_THRESHOLD:
            position = -1
            entry_eur, entry_gbp = row['eurusd'], row['gbpusd']
            capital -= SPREAD_COST * capital
    
    # Close any remaining position
    if position != 0:
        last = df.iloc[-1]
        if position == 1:
            pnl = ((last['eurusd'] - entry_eur) / entry_eur - 
                   (last['gbpusd'] - entry_gbp) / entry_gbp) * capital
        else:
            pnl = (-(last['eurusd'] - entry_eur) / entry_eur + 
                   (last['gbpusd'] - entry_gbp) / entry_gbp) * capital
        capital += pnl
        trades.append({'pnl': pnl, 'type': 'end'})
    
    # Calculate metrics
    wins = [t for t in trades if t['pnl'] > 0]
    losses = [t for t in trades if t['pnl'] < 0]
    win_rate = len(wins) / len(trades) * 100 if trades else 0
    avg_win = np.mean([t['pnl'] for t in wins]) if wins else 0
    avg_loss = np.mean([abs(t['pnl']) for t in losses]) if losses else 0
    gross_profit = sum(t['pnl'] for t in wins)
    gross_loss = abs(sum(t['pnl'] for t in losses))
    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
    
    equity_array = np.array(equity_curve)
    peak = np.maximum.accumulate(equity_array)
    drawdowns = (peak - equity_array) / peak
    max_drawdown = np.max(drawdowns) * 100
    
    # Calculate return
    total_return = (capital - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
    
    # Print results
    print("=" * 80)
    print("BACKTEST RESULTS")
    print("=" * 80)
    print()
    print("CAPITAL:")
    print(f"  Initial Capital:    ${INITIAL_CAPITAL:.2f}")
    print(f"  Final Capital:      ${capital:.2f}")
    print(f"  Total Return:       {total_return:+.1f}%")
    print(f"  Peak Capital:        ${peak_capital:.2f}")
    print()
    print("TRADES:")
    print(f"  Total Trades:        {len(trades)}")
    print(f"  Winning Trades:      {len(wins)}")
    print(f"  Losing Trades:       {len(losses)}")
    print(f"  Win Rate:            {win_rate:.1f}%")
    print(f"  Target Exits:        {sum(1 for t in trades if t['type'] == 'target')}")
    print(f"  Stop Losses:         {sum(1 for t in trades if t['type'] == 'stop')}")
    print()
    print("PROFITABILITY:")
    print(f"  Gross Profit:        ${gross_profit:.2f}")
    print(f"  Gross Loss:          ${gross_loss:.2f}")
    print(f"  Net Profit:           ${gross_profit - gross_loss:.2f}")
    print(f"  Profit Factor:        {profit_factor:.2f}")
    print(f"  Avg Win:              ${avg_win:.2f}")
    print(f"  Avg Loss:             ${avg_loss:.2f}")
    print(f"  Win/Loss Ratio:        {avg_win/avg_loss:.2f}" if avg_loss > 0 else "  Win/Loss Ratio:        N/A")
    print()
    print("RISK:")
    print(f"  Max Drawdown:         {max_drawdown:.1f}%")
    print()
    
    # Kelly calculation
    if avg_loss > 0:
        wlr = avg_win / avg_loss
        p = win_rate / 100
        kelly = (p * wlr - (1-p)) / wlr
        half_kelly = kelly * 0.5
        print("KELLY CRITERION:")
        print(f"  Raw Kelly:            {kelly*100:+.1f}%")
        print(f"  Half-Kelly:            {half_kelly*100:+.1f}%")
        if kelly > 0:
            print(f"  ✅ POSITIVE EDGE - Strategy is viable")
        else:
            print(f"  ❌ NEGATIVE EDGE - Strategy should NOT be traded")
    
    print()
    print("=" * 80)
    
    # Validation checks
    print("VALIDATION CHECKS:")
    print("-" * 80)
    checks = [
        ("Win Rate >= 55%", win_rate >= 55, f"{win_rate:.1f}%"),
        ("Profit Factor > 1.0", profit_factor > 1.0, f"{profit_factor:.2f}"),
        ("Net Profit > $0", capital > INITIAL_CAPITAL, f"${capital - INITIAL_CAPITAL:.2f}"),
        ("Positive Kelly", kelly > 0, f"{kelly*100:.1f}%"),
    ]
    
    all_passed = True
    for name, passed, value in checks:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status} {name}: {value}")
        if not passed:
            all_passed = False
    
    print()
    if all_passed:
        print("✅ BACKTEST VALIDATION PASSED")
        print("   Strategy is ready for live trading with aggressive position sizing.")
    else:
        print("❌ BACKTEST VALIDATION FAILED")
        print("   Review parameters before deploying.")
    
    return {
        'initial_capital': INITIAL_CAPITAL,
        'final_capital': capital,
        'total_return_pct': total_return,
        'total_trades': len(trades),
        'win_rate': win_rate,
        'profit_factor': profit_factor,
        'max_drawdown_pct': max_drawdown,
        'kelly_pct': kelly * 100,
    }


if __name__ == '__main__':
    run_aggressive_backtest()
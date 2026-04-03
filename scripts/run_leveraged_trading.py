#!/usr/bin/env python3
"""
Paper Trading with Leverage: GBP/USD vs USD/JPY

Configured for FXCM with leverage up to 100:1.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'paper_trading'))

import argparse
import logging
import pandas as pd
import numpy as np
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Strategy parameters (optimized for GBP/USD-USD/JPY)
LOOKBACK = 20
ENTRY = 3.0
EXIT = 1.0
STOP = 4.0
MIN_CORR = 0.50

# Transaction costs
SPREAD_COST = 1.3 / 10000  # 1.3 pips per pair

def run_leveraged_backtest(capital, leverage, verbose=True):
    """Run backtest with specified capital and leverage"""
    
    # Load data
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Parent directory
    gbpusd = pd.read_csv(os.path.join(base_dir, 'data/GBPUSD/ohlcv/GBPUSD-H1-COMBINED.csv'), parse_dates=['datetime'])
    usdjpy = pd.read_csv(os.path.join(base_dir, 'data/USDJPY/ohlcv/USDJPY-H1-COMBINED.csv'), parse_dates=['datetime'])
    
    gbpusd.set_index('datetime', inplace=True)
    usdjpy.set_index('datetime', inplace=True)
    
    df = pd.DataFrame({'pair1': gbpusd['close'], 'pair2': usdjpy['close']}).dropna()
    df = df.iloc[-5000:]  # Use last 5000 bars
    
    position_size = capital * leverage
    
    # Calculate indicators
    df['ret1'] = df['pair1'].pct_change()
    df['ret2'] = df['pair2'].pct_change()
    df['spread'] = df['ret1'] - df['ret2']
    df['spread_mean'] = df['spread'].rolling(LOOKBACK).mean()
    df['spread_std'] = df['spread'].rolling(LOOKBACK).std()
    df['zscore'] = (df['spread'] - df['spread_mean']) / df['spread_std']
    df = df.dropna()
    
    # Trading state
    cash = capital
    position = 0
    entry_p1 = entry_p2 = 0
    trades = []
    equity_curve = [capital]
    
    # Run backtest
    for i in range(1, len(df)):
        row = df.iloc[i]
        zscore = row['zscore']
        p1 = row['pair1']
        p2 = row['pair2']
        
        if np.isnan(zscore):
            continue
        
        # Exit logic
        if position == 1:  # Long spread
            pnl = ((p1 - entry_p1) / entry_p1 - (p2 - entry_p2) / entry_p2) * position_size
            pnl -= SPREAD_COST * position_size * 2
            
            if zscore > -EXIT:
                cash += pnl
                trades.append({'pnl': pnl, 'type': 'target'})
                position = 0
            elif zscore < -STOP:
                cash += pnl
                trades.append({'pnl': pnl, 'type': 'stop'})
                position = 0
                
        elif position == -1:  # Short spread
            pnl = (-(p1 - entry_p1) / entry_p1 + (p2 - entry_p2) / entry_p2) * position_size
            pnl -= SPREAD_COST * position_size * 2
            
            if zscore < EXIT:
                cash += pnl
                trades.append({'pnl': pnl, 'type': 'target'})
                position = 0
            elif zscore > STOP:
                cash += pnl
                trades.append({'pnl': pnl, 'type': 'stop'})
                position = 0
        
        # Entry logic
        if position == 0 and zscore < -ENTRY:
            position = 1
            entry_p1, entry_p2 = p1, p2
        elif position == 0 and zscore > ENTRY:
            position = -1
            entry_p1, entry_p2 = p1, p2
        
        # Track equity
        equity = cash
        if position != 0:
            if position == 1:
                unrealized = ((p1 - entry_p1) / entry_p1 - (p2 - entry_p2) / entry_p2) * position_size
            else:
                unrealized = (-(p1 - entry_p1) / entry_p1 + (p2 - entry_p2) / entry_p2) * position_size
            equity += unrealized
        equity_curve.append(equity)
    
    # Calculate metrics
    winning = [t for t in trades if t['pnl'] > 0]
    losing = [t for t in trades if t['pnl'] < 0]
    
    win_rate = len(winning) / len(trades) * 100 if trades else 0
    profit_factor = sum(t['pnl'] for t in winning) / abs(sum(t['pnl'] for t in losing)) if losing else 0
    total_return = (cash - capital) / capital * 100
    
    equity_arr = np.array(equity_curve)
    peak = np.maximum.accumulate(equity_arr)
    max_dd = np.max((peak - equity_arr) / peak) * 100
    
    if verbose:
        print(f"\n{'='*70}")
        print(f"BACKTEST RESULTS: {leverage}:1 Leverage")
        print(f"{'='*70}")
        print(f"Capital:           ${capital:,.0f}")
        print(f"Position Size:      ${position_size:,.0f}")
        print(f"Trades:            {len(trades)}")
        print(f"Win Rate:           {win_rate:.1f}%")
        print(f"Profit Factor:      {profit_factor:.2f}")
        print(f"Final Capital:       ${cash:,.2f}")
        print(f"Total Return:        {total_return:+.1f}%")
        print(f"Max Drawdown:        {max_dd:.1f}%")
        print(f"{'='*70}\n")
    
    return {
        'final_capital': cash,
        'total_return': total_return,
        'win_rate': win_rate,
        'profit_factor': profit_factor,
        'max_drawdown': max_dd,
        'trades': len(trades),
    }

def main():
    parser = argparse.ArgumentParser(description='Paper Trading with Leverage')
    parser.add_argument('--capital', type=float, default=100, help='Initial capital (default: 100)')
    parser.add_argument('--leverage', type=int, default=100, help='Leverage ratio (default: 100)')
    parser.add_argument('--mode', choices=['backtest', 'paper'], default='backtest', help='Mode (default: backtest)')
    args = parser.parse_args()
    
    print("="*80)
    print("PAPER TRADING WITH LEVERAGE")
    print("GBP/USD vs USD/JPY Statistical Arbitrage")
    print("="*80)
    print()
    print("STRATEGY PARAMETERS:")
    print(f"  Pair:                 GBP/USD vs USD/JPY")
    print(f"  Entry Threshold:      {ENTRY}")
    print(f"  Exit Threshold:       {EXIT}")
    print(f"  Stop Loss:             {STOP}")
    print(f"  Lookback:               {LOOKBACK}")
    print()
    print("LEVERAGE CONFIGURATION:")
    print(f"  Capital:              ${args.capital:,.0f}")
    print(f"  Leverage:              {args.leverage}:1")
    print(f"  Position Size:         ${args.capital * args.leverage:,.0f}")
    print()
    
    if args.mode == 'backtest':
        # Run multiple leverage levels for comparison
        print("RUNNING BACKTEST COMPARISON...")
        print()
        
        leverage_levels = [10, 25, 50, 100, 150, 200]
        results = []
        
        for lev in leverage_levels:
            print(f"Testing {lev}:1 leverage...")
            result = run_leveraged_backtest(args.capital, lev, verbose=False)
            results.append({'leverage': lev, **result})
        
        print()
        print("="*80)
        print("LEVERAGE COMPARISON")
        print("="*80)
        print()
        print(f"{'Leverage':<12} {'Position':<12} {'Return%':<12} {'Max DD%':<12} {'Final$$':<12} {'Status'}")
        print("-"*75)
        
        for r in results:
            if r['max_drawdown'] < 50:
                status = "SAFE ✅"
            elif r['max_drawdown'] < 80:
                status = "MODERATE ⚠️"
            else:
                status = "HIGH ⚠️"
            print(f"{r['leverage']:>10}:1   ${r['leverage']*args.capital:>9,.0f}   "
                  f"{r['total_return']:>+9.1f}%   {r['max_drawdown']:>9.1f}%   "
                  f"${r['final_capital']:>9.2f}   {status}")
        
        print()
        print("="*80)
        print("RECOMMENDATION")
        print("="*80)
        print()
        print(f"For ${args.capital:,.0f} account:")
        print()
        
        # Find optimal leverage
        safe_results = [r for r in results if r['max_drawdown'] < 50]
        if safe_results:
            best = max(safe_results, key=lambda x: x['total_return'])
            print(f"  RECOMMENDED: {best['leverage']}:1 leverage")
            print(f"  Position:          ${best['leverage'] * args.capital:,.0f}")
            print(f"  Expected Return:    {best['total_return']:+.1f}%")
            print(f"  Max Drawdown:        {best['max_drawdown']:.1f}%")
            print(f"  Final Capital:       ${best['final_capital']:,.2f}")
        else:
            print("  WARNING: All leverage levels show high drawdown")
            print("  Consider increasing capital or reducing leverage")
        
        print()
        print("="*80)
        
    else:
        # Paper trading mode (would need actual FXCM connection)
        print("Paper trading mode requires FXCM connection.")
        print("Run backtest first to validate strategy.")

if __name__ == '__main__':
    main()
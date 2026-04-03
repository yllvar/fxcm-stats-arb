#!/usr/bin/env python3
"""
Verify Backtest with Optimal Parameters
100:1 leverage, 2.5% risk per trade
"""

import pandas as pd
import numpy as np
import os
from pathlib import Path

# Best configurations from analysis
PAIRS_CONFIG = {
    'USDCAD': {'ma': 120, 'break': 0.005, 'trail': 0.020, 'spread': 1.5},
    'USDJPY': {'ma': 80, 'break': 0.003, 'trail': 0.015, 'spread': 1.2},
    'AUDNZD': {'ma': 150, 'break': 0.005, 'trail': 0.020, 'spread': 2.5},
}

INITIAL_CAPITAL = 100
LEVERAGE = 100
RISK_PER_TRADE = 0.025  # 2.5%

def load_pair(pair):
    """Load H1 data"""
    filepath = f"../data/{pair}/{pair}-H1.csv"
    if not os.path.exists(filepath):
        return None
    
    df = pd.read_csv(filepath, sep='\t', header=None,
                     names=['datetime', 'open', 'high', 'low', 'close', 'volume'],
                     parse_dates=['datetime'])
    df.set_index('datetime', inplace=True)
    return df

def backtest_with_compounding(df, pair, config, initial_capital, leverage, risk_pct):
    """Backtest with proper position sizing and compounding"""
    ma_period = config['ma']
    entry_break = config['break']
    trailing_stop_pct = config['trail']
    spread_pips = config['spread']
    
    close = df['close']
    ma = close.rolling(ma_period).mean()
    
    capital = initial_capital
    position = 0
    entry_price = 0
    highest_price = 0
    lowest_price = 0
    trades = []
    equity_curve = [capital]
    
    for i in range(ma_period + 1, len(df)):
        price = close.iloc[i]
        current_ma = ma.iloc[i]
        
        if pd.isna(current_ma):
            equity_curve.append(capital)
            continue
        
        # Check exits
        if position == 1:  # Long
            highest_price = max(highest_price, price)
            trailing_stop = highest_price * (1 - trailing_stop_pct)
            
            if price < current_ma or price < trailing_stop:
                # Calculate PnL in pips
                pips = (price - entry_price) / entry_price * 10000
                # Apply position sizing
                pip_value = risk_amount * leverage * 0.0001
                pnl = (pips - spread_pips) * pip_value
                capital += pnl
                trades.append({'pips': pips - spread_pips, 'pnl': pnl, 'capital': capital})
                position = 0
        
        elif position == -1:  # Short
            lowest_price = min(lowest_price, price)
            trailing_stop = lowest_price * (1 + trailing_stop_pct)
            
            if price > current_ma or price > trailing_stop:
                pips = -(price - entry_price) / entry_price * 10000
                pip_value = risk_amount * leverage * 0.0001
                pnl = (pips - spread_pips) * pip_value
                capital += pnl
                trades.append({'pips': pips - spread_pips, 'pnl': pnl, 'capital': capital})
                position = 0
        
        # Check entries
        if position == 0:
            if price > current_ma * (1 + entry_break):
                position = 1
                entry_price = price
                highest_price = price
                risk_amount = capital * risk_pct
            elif price < current_ma * (1 - entry_break):
                position = -1
                entry_price = price
                lowest_price = price
                risk_amount = capital * risk_pct
        
        equity_curve.append(capital)
    
    return trades, equity_curve

def main():
    print("=" * 100)
    print("VERIFICATION BACKTEST")
    print("100:1 Leverage, 2.5% Risk per Trade")
    print("=" * 100)
    print()
    
    # Test each pair
    all_trades = []
    combined_equity = None
    
    for pair, config in PAIRS_CONFIG.items():
        df = load_pair(pair)
        if df is None:
            print(f"{pair}: No data available")
            continue
        
        print(f"\n{'='*80}")
        print(f"BACKTESTING: {pair}")
        print(f"{'='*80}")
        print(f"  MA={config['ma']}, Break={config['break']}, Trail={config['trail']}")
        print(f"  Spread={config['spread']} pips")
        print()
        
        trades, equity = backtest_with_compounding(
            df, pair, config, INITIAL_CAPITAL, LEVERAGE, RISK_PER_TRADE
        )
        
        if len(trades) == 0:
            print(f"  No trades generated")
            continue
        
        # Calculate metrics
        winning = [t for t in trades if t['pnl'] > 0]
        losing = [t for t in trades if t['pnl'] < 0]
        
        wr = len(winning) / len(trades) * 100
        avg_win = np.mean([t['pnl'] for t in winning]) if winning else 0
        avg_loss = abs(np.mean([t['pnl'] for t in losing])) if losing else 0
        
        final_capital = equity[-1]
        total_return = (final_capital - INITIAL_CAPITAL) / INITIAL_CAPITAL * 100
        
        # Calculate max drawdown
        equity_arr = np.array(equity)
        peak = np.maximum.accumulate(equity_arr)
        drawdown = (peak - equity_arr) / peak * 100
        max_dd = np.max(drawdown)
        
        print(f"  Trades: {len(trades)}")
        print(f"  Win Rate: {wr:.1f}%")
        print(f"  Avg Win: \${avg_win:.2f}")
        print(f"  Avg Loss: \${avg_loss:.2f}")
        print(f"  Final Capital: \${final_capital:.2f}")
        print(f"  Total Return: {total_return:+.1f}%")
        print(f"  Max Drawdown: {max_dd:.1f}%")
        
        all_trades.extend(trades)
        
        # Combine equity curves
        if combined_equity is None:
            combined_equity = np.array(equity)
        else:
            min_len = min(len(combined_equity), len(equity))
            combined_equity = combined_equity[:min_len] + np.array(equity[:min_len]) - INITIAL_CAPITAL
    
    # Combined results
    print(f"\n{'='*80}")
    print("COMBINED PORTFOLIO RESULTS")
    print(f"{'='*80}")
    
    if combined_equity is not None:
        final_capital = combined_equity[-1]
        total_return = (final_capital - INITIAL_CAPITAL * len(PAIRS_CONFIG)) / (INITIAL_CAPITAL * len(PAIRS_CONFIG)) * 100
        
        # Calculate combined metrics
        winning = [t for t in all_trades if t['pnl'] > 0]
        losing = [t for t in all_trades if t['pnl'] < 0]
        
        wr = len(winning) / len(all_trades) * 100 if all_trades else 0
        
        print(f"  Total Trades: {len(all_trades)}")
        print(f"  Win Rate: {wr:.1f}%")
        print(f"  Final Capital: \${final_capital:.2f}")
        print(f"  Total Return: {total_return:+.1f}%")
        
        # Monthly breakdown
        print()
        print("MONTHLY BREAKDOWN:")
        trades_per_month = len(all_trades) / (len(combined_equity) / 24 / 30)  # Approximate
        monthly_return = total_return / (len(combined_equity) / 24 / 30)
        print(f"  Trades per Month: {trades_per_month:.1f}")
        print(f"  Monthly Return: {monthly_return:+.2f}%")

if __name__ == "__main__":
    main()

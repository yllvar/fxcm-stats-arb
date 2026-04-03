#!/usr/bin/env python3
"""
Proper Backtest with Spread Costs
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

import pandas as pd
import numpy as np

def load_h1_data():
    """Load H1 data"""
    base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    def load_pair(pair_name):
        """Load and combine monthly H1 files"""
        ohlcv_dir = os.path.join(base, f'data/{pair_name}/ohlcv')
        files = sorted([f for f in os.listdir(ohlcv_dir) if f.startswith(f'{pair_name}-H1')])
        
        dfs = []
        for f in files:
            df = pd.read_csv(os.path.join(ohlcv_dir, f), parse_dates=['datetime'])
            df.set_index('datetime', inplace=True)
            dfs.append(df)
        
        return pd.concat(dfs).sort_index()
    
    eurusd = load_pair('EURUSD')
    gbpusd = load_pair('GBPUSD')
    usdjpy = load_pair('USDJPY')
    
    return eurusd, gbpusd, usdjpy

def backtest_with_spread(df, pair1, pair2, lookback, entry, exit_thresh, stop_loss, spread_pips):
    """
    Backtest with proper spread cost calculation
    """
    # Calculate spread (log ratio)
    spread = np.log(df[pair1]) - np.log(df[pair2])
    spread_mean = spread.rolling(lookback).mean()
    spread_std = spread.rolling(lookback).std()
    zscore = (spread - spread_mean) / spread_std
    
    # Trading variables
    position = 0
    entry_z = 0
    entry_price1 = 0
    entry_price2 = 0
    trades = []
    
    for i in range(lookback + 1, len(df)):
        z = zscore.iloc[i]
        
        if pd.isna(z):
            continue
        
        price1 = df[pair1].iloc[i]
        price2 = df[pair2].iloc[i]
        
        if position == 1:
            # Long spread: long pair1, short pair2
            # Calculate PnL in pips
            pnl_pips = ((price1 - entry_price1) / entry_price1 * 10000 - 
                       (price2 - entry_price2) / entry_price2 * 10000)
            
            if z > -exit_thresh:
                trades.append(pnl_pips - spread_pips)  # Deduct spread
                position = 0
            elif z < -stop_loss:
                trades.append(pnl_pips - spread_pips)
                position = 0
                
        elif position == -1:
            # Short spread: short pair1, long pair2
            pnl_pips = (-(price1 - entry_price1) / entry_price1 * 10000 + 
                       (price2 - entry_price2) / entry_price2 * 10000)
            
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
                entry_price1 = price1
                entry_price2 = price2
            elif z > entry:
                position = -1
                entry_price1 = price1
                entry_price2 = price2
    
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
    print("PROPER BACKTEST WITH SPREAD COSTS")
    print("=" * 80)
    print()
    
    # Load data
    eurusd, gbpusd, usdjpy = load_h1_data()
    print(f"Loaded {len(eurusd)} H1 bars")
    print()
    
    # Test EUR/USD vs GBP/USD
    df = pd.DataFrame({
        'EURUSD': eurusd['close'],
        'GBPUSD': gbpusd['close']
    }).dropna()
    
    print("Testing EUR/USD vs GBP/USD")
    print(f"Spread cost: 2.3 pips per round-trip")
    print()
    
    # Test different parameters
    test_params = [
        (20, 2.0, 0.5, 2.5),  # From previous analysis
        (20, 2.0, 1.0, 3.0),
        (20, 2.5, 0.5, 2.0),
        (30, 2.0, 0.5, 2.5),
        (30, 2.5, 0.5, 2.0),
        (30, 3.0, 1.0, 3.0),
    ]
    
    print(f"{'LB':>3} {'E':>4} {'Ex':>4} {'S':>4} {'Trades':>6} {'WR%':>5} {'AvgW':>7} {'AvgL':>7} {'PF':>5} {'Kelly':>6} {'Pips':>7}")
    print("-" * 75)
    
    for lookback, entry, ext, stop in test_params:
        result = backtest_with_spread(df, 'EURUSD', 'GBPUSD', lookback, entry, ext, stop, 2.3)
        
        if result:
            print(f"{lookback:>3} {entry:>4.1f} {ext:>4.1f} {stop:>4.1f} {result['trades']:>6} "
                  f"{result['win_rate']:>5.1f} {result['avg_win']:>7.2f} {result['avg_loss']:>7.2f} "
                  f"{result['profit_factor']:>5.2f} {result['kelly']:>+6.1f} {result['total_pips']:>+7.0f}")

if __name__ == '__main__':
    main()

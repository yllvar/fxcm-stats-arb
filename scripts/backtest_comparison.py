#!/usr/bin/env python
"""
Backtest Comparison: Old vs New Strategy with Kelly/Compounding

Compares:
1. Old strategy (no entry confirmation, no min holding)
2. New strategy (entry confirmation + min holding)
3. Kelly/Compounding impact analysis
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pandas as pd
import numpy as np
from datetime import datetime
import logging

from src.strategy.statistical_arb import StatisticalArbitrageStrategy
from src.risk.risk_manager import RiskManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_data(data_dir: str = None, max_bars: int = 5000) -> tuple:
    """Load EUR/USD and GBP/USD data"""
    
    if data_dir is None:
        # Get absolute path relative to this script
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        data_dir = os.path.join(base_dir, 'data')
    
    eurusd_path = os.path.join(data_dir, 'EURUSD/ohlcv/EURUSD-H1-COMBINED.csv')
    gbpusd_path = os.path.join(data_dir, 'GBPUSD/ohlcv/GBPUSD-H1-COMBINED.csv')
    
    print(f"Loading data from {data_dir}...")
    
    eurusd = pd.read_csv(eurusd_path, parse_dates=['datetime'])
    gbpusd = pd.read_csv(gbpusd_path, parse_dates=['datetime'])
    
    # Set datetime index
    eurusd.set_index('datetime', inplace=True)
    gbpusd.set_index('datetime', inplace=True)
    
    # Use last max_bars for backtest
    if len(eurusd) > max_bars:
        eurusd = eurusd.iloc[-max_bars:]
    if len(gbpusd) > max_bars:
        gbpusd = gbpusd.iloc[-max_bars:]
    
    print(f"Loaded {len(eurusd)} bars of EUR/USD and {len(gbpusd)} bars of GBP/USD")
    return eurusd, gbpusd


def calculate_indicators(eurusd: pd.DataFrame, gbpusd: pd.DataFrame, 
                         lookback: int = 15) -> pd.DataFrame:
    """Calculate trading indicators"""
    
    # Merge data
    df = pd.DataFrame({
        'eurusd_close': eurusd['close'],
        'gbpusd_close': gbpusd['close']
    }).dropna()
    
    # Calculate returns
    df['eurusd_return'] = df['eurusd_close'].pct_change()
    df['gbpusd_return'] = df['gbpusd_close'].pct_change()
    
    # Calculate spread
    df['spread'] = df['eurusd_return'] - df['gbpusd_return']
    
    # Rolling statistics
    df['spread_mean'] = df['spread'].rolling(lookback).mean()
    df['spread_std'] = df['spread'].rolling(lookback).std()
    
    # Z-score
    df['zscore'] = (df['spread'] - df['spread_mean']) / df['spread_std']
    
    # Correlation
    df['correlation'] = df['eurusd_return'].rolling(lookback).corr(df['gbpusd_return'])
    
    return df.dropna()


def run_backtest_old_strategy(df: pd.DataFrame, 
                               initial_capital: float = 10000) -> dict:
    """Run backtest with OLD strategy (no confirmation, no min holding)"""
    
    print("\n" + "="*60)
    print("BACKTEST: OLD STRATEGY")
    print("="*60)
    print("Config: entry_threshold=2.5, exit_threshold=0.8, stop_loss=3.2")
    print("        NO entry confirmation, NO min holding")
    
    strategy = StatisticalArbitrageStrategy(
        lookback_period=15,
        entry_threshold=2.5,
        exit_threshold=0.8,
        stop_loss_threshold=3.2,
        min_correlation=0.65,
        entry_confirmation_bars=0,   # NO confirmation
        min_holding_bars=0,          # NO min holding
        use_trailing_stop=False      # NO trailing stop
    )
    
    return _run_backtest(df, strategy, initial_capital, "OLD")


def run_backtest_new_strategy(df: pd.DataFrame, 
                               initial_capital: float = 10000) -> dict:
    """Run backtest with NEW strategy (confirmation + min holding)"""
    
    print("\n" + "="*60)
    print("BACKTEST: NEW STRATEGY (with improvements)")
    print("="*60)
    print("Config: entry_threshold=2.5, exit_threshold=0.8, stop_loss=3.2")
    print("        WITH 2-bar confirmation, 3-bar min holding, trailing stop")
    
    strategy = StatisticalArbitrageStrategy(
        lookback_period=15,
        entry_threshold=2.5,
        exit_threshold=0.8,
        stop_loss_threshold=3.2,
        min_correlation=0.65,
        entry_confirmation_bars=2,   # NEW: 2-bar confirmation
        min_holding_bars=3,          # NEW: 3-bar min holding
        use_trailing_stop=True       # NEW: trailing stop
    )
    
    return _run_backtest(df, strategy, initial_capital, "NEW")


def _run_backtest(df: pd.DataFrame, strategy: StatisticalArbitrageStrategy,
                  initial_capital: float, label: str) -> dict:
    """Core backtest logic"""
    
    capital = initial_capital
    peak_capital = capital
    positions = []
    trades = []
    equity_curve = [capital]
    
    position_size_pct = 0.10  # 10% per position
    spread_cost_pips = 1.0
    slippage_pips = 0.3
    
    for i in range(1, len(df)):
        row = df.iloc[i]
        timestamp = df.index[i]
        zscore = row['zscore']
        correlation = row['correlation']
        
        # Check correlation
        if np.isnan(correlation) or correlation < 0.65:
            continue
        
        # Update strategy counters
        strategy.current_bar = i
        if abs(zscore) > strategy.entry_threshold:
            strategy.extreme_bars += 1
        else:
            strategy.extreme_bars = 0
        
        # Check exits first
        for pos in positions[:]:
            should_exit = False
            exit_reason = ""
            
            # Calculate holding bars
            bars_held = i - pos['entry_bar']
            
            # Check minimum holding period
            if bars_held < strategy.min_holding_bars:
                continue
            
            # Update trailing stop
            if strategy.use_trailing_stop:
                if pos['direction'] == 1:  # Long
                    new_stop = zscore - strategy.stop_loss_threshold * 0.5
                    pos['trailing_stop'] = max(pos.get('trailing_stop', -999), new_stop)
                else:  # Short
                    new_stop = zscore + strategy.stop_loss_threshold * 0.5
                    pos['trailing_stop'] = min(pos.get('trailing_stop', 999), new_stop)
            
            # Exit conditions
            if pos['direction'] == 1:  # Long spread
                if zscore > -strategy.exit_threshold:
                    should_exit = True
                    exit_reason = "Take profit"
                elif zscore < -strategy.stop_loss_threshold:
                    should_exit = True
                    exit_reason = "Stop loss"
                elif strategy.use_trailing_stop and zscore < pos.get('trailing_stop', -999):
                    should_exit = True
                    exit_reason = "Trailing stop"
            else:  # Short spread
                if zscore < strategy.exit_threshold:
                    should_exit = True
                    exit_reason = "Take profit"
                elif zscore > strategy.stop_loss_threshold:
                    should_exit = True
                    exit_reason = "Stop loss"
                elif strategy.use_trailing_stop and zscore > pos.get('trailing_stop', 999):
                    should_exit = True
                    exit_reason = "Trailing stop"
            
            if should_exit:
                # Calculate P&L
                entry_price_eurusd = pos['entry_eurusd']
                entry_price_gbpusd = pos['entry_gbpusd']
                exit_price_eurusd = row['eurusd_close']
                exit_price_gbpusd = row['gbpusd_close']
                
                eurusd_return = (exit_price_eurusd - entry_price_eurusd) / entry_price_eurusd
                gbpusd_return = (exit_price_gbpusd - entry_price_gbpusd) / entry_price_gbpusd
                
                if pos['direction'] == 1:
                    pnl = (eurusd_return - gbpusd_return) * pos['size'] * capital
                else:
                    pnl = (-eurusd_return + gbpusd_return) * pos['size'] * capital
                
                # Deduct exit costs
                exit_cost = (spread_cost_pips + slippage_pips) / 10000 * pos['size'] * capital
                pnl -= exit_cost
                
                # Record trade
                trades.append({
                    'entry_time': pos['entry_time'],
                    'exit_time': timestamp,
                    'direction': 'LONG' if pos['direction'] == 1 else 'SHORT',
                    'entry_zscore': pos['entry_zscore'],
                    'exit_zscore': zscore,
                    'bars_held': bars_held,
                    'pnl': pnl,
                    'exit_reason': exit_reason
                })
                
                capital += pnl
                positions.remove(pos)
        
        # Check entry (only if not at max positions)
        if len(positions) < 2:
            # Check if Z is extreme and confirmed
            if abs(zscore) > strategy.entry_threshold and strategy.extreme_bars >= strategy.entry_confirmation_bars:
                # Determine direction
                if zscore < -strategy.entry_threshold:
                    direction = 1  # Long spread
                else:
                    direction = -1  # Short spread
                
                # Calculate position size
                position_size = position_size_pct
                
                # Calculate entry costs
                entry_cost = (spread_cost_pips + slippage_pips) / 10000 * position_size * capital
                
                # Open position
                positions.append({
                    'direction': direction,
                    'entry_time': timestamp,
                    'entry_bar': i,
                    'entry_zscore': zscore,
                    'entry_eurusd': row['eurusd_close'],
                    'entry_gbpusd': row['gbpusd_close'],
                    'size': position_size,
                    'trailing_stop': zscore - strategy.stop_loss_threshold if direction == 1 else zscore + strategy.stop_loss_threshold
                })
                
                capital -= entry_cost
        
        # Track equity
        equity_curve.append(capital)
        if capital > peak_capital:
            peak_capital = capital
    
    # Close remaining positions
    for pos in positions:
        last_row = df.iloc[-1]
        eurusd_return = (last_row['eurusd_close'] - pos['entry_eurusd']) / pos['entry_eurusd']
        gbpusd_return = (last_row['gbpusd_close'] - pos['entry_gbpusd']) / pos['entry_gbpusd']
        
        if pos['direction'] == 1:
            pnl = (eurusd_return - gbpusd_return) * pos['size'] * capital
        else:
            pnl = (-eurusd_return + gbpusd_return) * pos['size'] * capital
        
        capital += pnl
        trades.append({
            'entry_time': pos['entry_time'],
            'exit_time': df.index[-1],
            'direction': 'LONG' if pos['direction'] == 1 else 'SHORT',
            'entry_zscore': pos['entry_zscore'],
            'exit_zscore': last_row['zscore'],
            'bars_held': len(df) - pos['entry_bar'],
            'pnl': pnl,
            'exit_reason': 'End of data'
        })
    
    # Calculate metrics
    trades_df = pd.DataFrame(trades) if trades else pd.DataFrame()
    
    if len(trades_df) > 0:
        winning = trades_df[trades_df['pnl'] > 0]
        losing = trades_df[trades_df['pnl'] <= 0]
        
        total_trades = len(trades_df)
        win_rate = len(winning) / total_trades * 100 if total_trades > 0 else 0
        gross_profit = winning['pnl'].sum() if len(winning) > 0 else 0
        gross_loss = abs(losing['pnl'].sum()) if len(losing) > 0 else 0
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        avg_win = winning['pnl'].mean() if len(winning) > 0 else 0
        avg_loss = losing['pnl'].mean() if len(losing) > 0 else 0
        avg_holding = trades_df['bars_held'].mean()
        max_holding = trades_df['bars_held'].max()
        min_holding = trades_df['bars_held'].min()
    else:
        total_trades = 0
        win_rate = 0
        gross_profit = 0
        gross_loss = 0
        profit_factor = 0
        avg_win = 0
        avg_loss = 0
        avg_holding = 0
        max_holding = 0
        min_holding = 0
    
    # Calculate drawdown
    equity_array = np.array(equity_curve)
    peak = np.maximum.accumulate(equity_array)
    drawdowns = (peak - equity_array) / peak
    max_drawdown = np.max(drawdowns) * 100
    
    # Final metrics
    total_return = (capital / initial_capital - 1) * 100
    
    return {
        'label': label,
        'initial_capital': initial_capital,
        'final_capital': capital,
        'total_return_pct': total_return,
        'total_trades': total_trades,
        'win_rate': win_rate,
        'gross_profit': gross_profit,
        'gross_loss': gross_loss,
        'profit_factor': profit_factor,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'avg_holding_bars': avg_holding,
        'max_holding_bars': max_holding,
        'min_holding_bars': min_holding,
        'max_drawdown_pct': max_drawdown,
        'trades_df': trades_df,
        'equity_curve': equity_curve
    }


def print_comparison(old_result: dict, new_result: dict):
    """Print side-by-side comparison"""
    
    print("\n" + "="*70)
    print("BACKTEST COMPARISON RESULTS")
    print("="*70)
    
    print(f"\n{'Metric':<25} {'OLD Strategy':<20} {'NEW Strategy':<20} {'Change':<15}")
    print("-"*70)
    
    # Trade statistics
    print(f"{'Total Trades':<25} {old_result['total_trades']:<20} {new_result['total_trades']:<20} {new_result['total_trades'] - old_result['total_trades']:+d}")
    print(f"{'Win Rate':<25} {old_result['win_rate']:.1f}%{'':<15} {new_result['win_rate']:.1f}%{'':<15} {new_result['win_rate'] - old_result['win_rate']:+.1f}%")
    print(f"{'Profit Factor':<25} {old_result['profit_factor']:.2f}{'':<16} {new_result['profit_factor']:.2f}{'':<16} {new_result['profit_factor'] - old_result['profit_factor']:+.2f}")
    
    # P&L statistics
    print(f"\n{'Final Capital':<25} ${old_result['final_capital']:,.2f}{'':<13} ${new_result['final_capital']:,.2f}{'':<13} ${new_result['final_capital'] - old_result['final_capital']:+,.2f}")
    print(f"{'Total Return':<25} {old_result['total_return_pct']:.2f}%{'':<14} {new_result['total_return_pct']:.2f}%{'':<14} {new_result['total_return_pct'] - old_result['total_return_pct']:+.2f}%")
    print(f"{'Gross Profit':<25} ${old_result['gross_profit']:,.2f}{'':<13} ${new_result['gross_profit']:,.2f}{'':<13}")
    print(f"{'Gross Loss':<25} ${old_result['gross_loss']:,.2f}{'':<13} ${new_result['gross_loss']:,.2f}{'':<13}")
    print(f"{'Avg Win':<25} ${old_result['avg_win']:,.2f}{'':<13} ${new_result['avg_win']:,.2f}{'':<13}")
    print(f"{'Avg Loss':<25} ${old_result['avg_loss']:,.2f}{'':<13} ${new_result['avg_loss']:,.2f}{'':<13}")
    
    # Holding period
    print(f"\n{'Avg Holding (bars)':<25} {old_result['avg_holding_bars']:.1f}{'':<16} {new_result['avg_holding_bars']:.1f}{'':<16} {new_result['avg_holding_bars'] - old_result['avg_holding_bars']:+.1f}")
    print(f"{'Min Holding (bars)':<25} {old_result['min_holding_bars']}{'':<19} {new_result['min_holding_bars']}{'':<19}")
    print(f"{'Max Holding (bars)':<25} {old_result['max_holding_bars']}{'':<19} {new_result['max_holding_bars']}{'':<19}")
    
    # Risk metrics
    print(f"\n{'Max Drawdown':<25} {old_result['max_drawdown_pct']:.2f}%{'':<14} {new_result['max_drawdown_pct']:.2f}%{'':<14} {new_result['max_drawdown_pct'] - old_result['max_drawdown_pct']:+.2f}%")
    
    print("\n" + "="*70)


def analyze_kelly_impact(old_result: dict, new_result: dict):
    """Analyze Kelly Criterion impact"""
    
    print("\n" + "="*70)
    print("KELLY CRITERION ANALYSIS")
    print("="*70)
    
    # Calculate Kelly for each strategy
    for result in [old_result, new_result]:
        label = result['label']
        win_rate = result['win_rate'] / 100
        avg_win = abs(result['avg_win'])
        avg_loss = abs(result['avg_loss']) if result['avg_loss'] != 0 else 1
        
        # Kelly formula: f = (p*b - q) / b
        # where p = win_rate, q = 1-p, b = avg_win/avg_loss
        b = avg_win / avg_loss if avg_loss > 0 else 1
        q = 1 - win_rate
        
        if win_rate > 0 and b > 0:
            kelly = (win_rate * b - q) / b
            half_kelly = max(0, kelly * 0.5)
        else:
            kelly = 0
            half_kelly = 0
        
        print(f"\n{label} Strategy:")
        print(f"  Win Rate: {win_rate:.1%}")
        print(f"  Win/Loss Ratio: {b:.2f}")
        print(f"  Raw Kelly: {kelly:.2%}")
        print(f"  Half-Kelly: {half_kelly:.2%}")
        
        if kelly < 0:
            print(f"  ⚠️  NEGATIVE EDGE - Kelly says DO NOT TRADE")
        elif kelly < 0.05:
            print(f"  ⚠️  WEAK EDGE - Very small position sizes")
        else:
            print(f"  ✅ POSITIVE EDGE - Kelly recommends {half_kelly:.1%} position size")
    
    print("\n" + "="*70)


def main():
    """Run the backtest comparison"""
    
    print("\n" + "="*70)
    print("STATISTICAL ARBITRAGE BACKTEST COMPARISON")
    print("="*70)
    
    # Load data
    eurusd, gbpusd = load_data(max_bars=5000)
    
    # Calculate indicators
    df = calculate_indicators(eurusd, gbpusd, lookback=15)
    
    print(f"\nBacktest period: {df.index[0]} to {df.index[-1]}")
    print(f"Total bars: {len(df)}")
    
    # Run backtests
    old_result = run_backtest_old_strategy(df, initial_capital=10000)
    new_result = run_backtest_new_strategy(df, initial_capital=10000)
    
    # Print comparison
    print_comparison(old_result, new_result)
    
    # Analyze Kelly impact
    analyze_kelly_impact(old_result, new_result)
    
    # Summary
    print("\n" + "="*70)
    print("SUMMARY")
    print("="*70)
    
    if new_result['win_rate'] > old_result['win_rate']:
        print(f"✅ Win rate IMPROVED: {old_result['win_rate']:.1f}% → {new_result['win_rate']:.1f}%")
    else:
        print(f"❌ Win rate DECLINED: {old_result['win_rate']:.1f}% → {new_result['win_rate']:.1f}%")
    
    if new_result['total_return_pct'] > old_result['total_return_pct']:
        print(f"✅ Returns IMPROVED: {old_result['total_return_pct']:.2f}% → {new_result['total_return_pct']:.2f}%")
    else:
        print(f"❌ Returns DECLINED: {old_result['total_return_pct']:.2f}% → {new_result['total_return_pct']:.2f}%")
    
    print(f"\nAvg holding period: {old_result['avg_holding_bars']:.1f} → {new_result['avg_holding_bars']:.1f} bars")
    print(f"(Min holding increased from {old_result['min_holding_bars']} to {new_result['min_holding_bars']} bars)")
    
    print("\n" + "="*70)


if __name__ == '__main__':
    main()

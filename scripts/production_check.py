#!/usr/bin/env python
"""
Production Readiness Check: GBP/USD vs USD/JPY
Optimized parameters from grid search: entry=3.0, exit=1.0, stop=4.0
"""
import pandas as pd
import numpy as np

# Load GBP/USD and USD/JPY data
gbpusd = pd.read_csv('./data/GBPUSD/ohlcv/GBPUSD-H1-COMBINED.csv', parse_dates=['datetime'])
usdjpy = pd.read_csv('./data/USDJPY/ohlcv/USDJPY-H1-COMBINED.csv', parse_dates=['datetime'])
gbpusd.set_index('datetime', inplace=True)
usdjpy.set_index('datetime', inplace=True)

# Use same data range as grid search (last 5000 bars)
df = pd.DataFrame({'pair1': gbpusd['close'], 'pair2': usdjpy['close']}).dropna().iloc[-5000:]
df['pair1_ret'] = df['pair1'].pct_change()
df['pair2_ret'] = df['pair2'].pct_change()
df['spread'] = df['pair1_ret'] - df['pair2_ret']

# Transaction costs
spread_cost = 1.3 / 10000  # 1.3 pips per pair

# OPTIMIZED PARAMETERS for GBP/USD-USD/JPY
params = (20, 3.0, 1.0, 4.0)  # lookback, entry, exit, stop
lookback, entry, exit_th, stop_loss = params

df_temp = df.copy()
df_temp['spread_mean'] = df_temp['spread'].rolling(lookback).mean()
df_temp['spread_std'] = df_temp['spread'].rolling(lookback).std()
df_temp['zscore'] = (df_temp['spread'] - df_temp['spread_mean']) / df_temp['spread_std']
df_temp = df_temp.dropna()

capital = 10000
position_size = 0.10  # 10% position sizing
position = 0
entry_p1 = entry_p2 = entry_bar = 0
trades = []

for i in range(1, len(df_temp)):
    row = df_temp.iloc[i]
    zscore = row['zscore']
    
    # Skip if NaN
    if np.isnan(zscore):
        continue
    
    bars_held = i - entry_bar if position != 0 else 0
    
    # Exit logic
    if position == 1:  # Long spread
        pnl = ((row['pair1'] - entry_p1) / entry_p1 - (row['pair2'] - entry_p2) / entry_p2) * position_size * capital
        if zscore > -exit_th:
            trades.append({'pnl': pnl - spread_cost * position_size * capital * 2, 'bars': bars_held, 'exit': 'target'})
            capital += pnl - spread_cost * position_size * capital * 2
            position = 0
        elif zscore < -stop_loss:
            trades.append({'pnl': pnl - spread_cost * position_size * capital * 2, 'bars': bars_held, 'exit': 'stop'})
            capital += pnl - spread_cost * position_size * capital * 2
            position = 0
    elif position == -1:  # Short spread
        pnl = (-(row['pair1'] - entry_p1) / entry_p1 + (row['pair2'] - entry_p2) / entry_p2) * position_size * capital
        if zscore < exit_th:
            trades.append({'pnl': pnl - spread_cost * position_size * capital * 2, 'bars': bars_held, 'exit': 'target'})
            capital += pnl - spread_cost * position_size * capital * 2
            position = 0
        elif zscore > stop_loss:
            trades.append({'pnl': pnl - spread_cost * position_size * capital * 2, 'bars': bars_held, 'exit': 'stop'})
            capital += pnl - spread_cost * position_size * capital * 2
            position = 0
    
    # Entry logic
    if position == 0:
        if zscore < -entry:
            position = 1
            entry_p1, entry_p2, entry_bar = row['pair1'], row['pair2'], i
            capital -= spread_cost * position_size * capital * 2
        elif zscore > entry:
            position = -1
            entry_p1, entry_p2, entry_bar = row['pair1'], row['pair2'], i
            capital -= spread_cost * position_size * capital * 2

# Calculate metrics
wins = [t for t in trades if t['pnl'] > 0]
losses = [t for t in trades if t['pnl'] < 0]

win_rate = len(wins) / len(trades) * 100 if trades else 0
pf = sum(w['pnl'] for w in wins) / abs(sum(l['pnl'] for l in losses)) if losses else 0
net = sum(t['pnl'] for t in trades)
total_return = (capital - 10000) / 10000 * 100

avg_win = np.mean([w['pnl'] for w in wins]) if wins else 0
avg_loss = np.mean([abs(l['pnl']) for l in losses]) if losses else 0
wlr = avg_win / avg_loss if avg_loss > 0 else 1
kelly = (win_rate/100 * wlr - (1-win_rate/100)) / wlr

print('='*80)
print('PRODUCTION READINESS CHECK')
print('GBP/USD vs USD/JPY (OPTIMIZED)')
print('='*80)
print(f'Parameters: lookback={lookback}, entry={entry}, exit={exit_th}, stop={stop_loss}')
print(f'Period: {df_temp.index[0]} to {df_temp.index[-1]} ({len(df_temp)} bars)')
print()
print(f'Total Trades: {len(trades)}')
print(f'Win Rate: {win_rate:.1f}%')
print(f'Profit Factor: {pf:.2f}')
print(f'Net Profit: ${net:.2f}')
print(f'Return: {total_return:.2f}%')
print(f'Kelly: {kelly*100:.2f}%')
print()
print(f'Target exits: {sum(1 for t in trades if t["exit"]=="target")}')
print(f'Stop losses: {sum(1 for t in trades if t["exit"]=="stop")}')
print()

# Production criteria
checks = []
checks.append(('Win Rate >= 55%', win_rate >= 55, f'{win_rate:.1f}%'))
checks.append(('Profit Factor > 1.0', pf > 1.0, f'{pf:.2f}'))
checks.append(('Net Profit > 0', net > 0, f'${net:.2f}'))
checks.append(('Positive Kelly', kelly > 0, f'{kelly*100:.2f}%'))

print('PRODUCTION CRITERIA:')
for name, passed, value in checks:
    status = 'PASS' if passed else 'FAIL'
    print(f'  [{status}] {name}: {value}')

all_passed = all(c[1] for c in checks)
print()
if all_passed:
    print('PRODUCTION READY!')
    print()
    print('DEPLOYMENT INFO:')
    print(f'  Pair: GBP/USD vs USD/JPY')
    print(f'  Entry Threshold: {entry}')
    print(f'  Exit Threshold: {exit_th}')
    print(f'  Stop Loss: {stop_loss}')
    print(f'  Lookback: {lookback}')
    print(f'  Position Size: {position_size*100:.0f}%')
    print(f'  Expected Win Rate: {win_rate:.1f}%')
    print(f'  Expected Profit Factor: {pf:.2f}')
else:
    print('NOT PRODUCTION READY - needs adjustment')
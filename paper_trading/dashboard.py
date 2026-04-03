"""
Dashboard Module

Real-time console dashboard for paper trading
"""

import os
import sys
from typing import Dict, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class TradingDashboard:
    """
    Real-time console dashboard for paper trading
    """
    
    def __init__(self, refresh_interval: int = 10):
        """
        Initialize dashboard
        
        Args:
            refresh_interval: Refresh interval in seconds
        """
        self.refresh_interval = refresh_interval
        self.last_update = None
        
        # Performance data
        self.performance: Dict = {}
        self.positions: List[Dict] = []
        self.recent_trades: List[Dict] = []
        self.current_data: Dict = {}
        
        # Counters
        self.updates = 0
        self.signals_generated = 0
        self.orders_executed = 0
    
    def update(self, 
               performance: Dict,
               positions: List[Dict],
               recent_trades: List[Dict],
               current_data: Dict,
               signal: Dict = None):
        """
        Update dashboard data
        
        Args:
            performance: Performance metrics
            positions: Open positions
            recent_trades: Recent trades
            current_data: Current market data
            signal: Current signal (optional)
        """
        
        self.performance = performance
        self.positions = positions
        self.recent_trades = recent_trades[-5:] if recent_trades else []  # Last 5 trades
        self.current_data = current_data
        self.last_update = datetime.now()
        self.updates += 1
        
        if signal and signal.get('action') != 'HOLD':
            self.signals_generated += 1
        
        # Clear screen and redraw
        self._clear_screen()
        self._draw()
    
    def _clear_screen(self):
        """Clear console screen"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def _draw(self):
        """Draw dashboard"""
        
        # Header
        print("╔" + "═" * 68 + "╗")
        print("║" + " PAPER TRADING DASHBOARD ".center(68) + "║")
        print("║" + f" {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ".center(68) + "║")
        print("╚" + "═" * 68 + "╝")
        
        # Current Market Data
        print("\n📈 MARKET DATA")
        print("-" * 70)
        if self.current_data:
            eurusd = self.current_data.get('eurusd', {})
            gbpusd = self.current_data.get('gbpusd', {})
            print(f"  EUR/USD: {eurusd.get('close', 0):.5f}  |  "
                  f"GBP/USD: {gbpusd.get('close', 0):.5f}  |  "
                  f"Bar: {self.current_data.get('index', 0)}")
        else:
            print("  Waiting for data...")
        
        # Account Summary
        print("\n💰 ACCOUNT SUMMARY")
        print("-" * 70)
        perf = self.performance
        equity = perf.get('equity', 0)
        initial = perf.get('current_capital', 10000)
        ret = perf.get('total_return_pct', 0)
        dd = perf.get('drawdown_pct', 0)
        
        # Color coding based on performance
        ret_symbol = "▲" if ret > 0 else "▼" if ret < 0 else "="
        dd_symbol = "⚠️" if dd > 5 else "✓" if dd < 2 else "○"
        
        print(f"  Equity: ${equity:>12,.2f}  |  Return: {ret_symbol} {ret:>6.2f}%  |  DD: {dd_symbol} {dd:>5.2f}%")
        print(f"  Capital: ${perf.get('current_capital', 0):>11,.2f}  |  Open: {perf.get('open_positions', 0)}  |  "
              f"Trades: {perf.get('total_trades', 0)}")
        
        # Trade Statistics
        print("\n📊 TRADE STATISTICS")
        print("-" * 70)
        wr = perf.get('win_rate', 0)
        pf = perf.get('profit_factor', 0)
        net = perf.get('net_profit', 0)
        
        print(f"  Win Rate: {wr:>6.1f}%  |  Profit Factor: {pf:>6.2f}  |  Net P&L: ${net:>10,.2f}")
        print(f"  Wins: {perf.get('winning_trades', 0)}  |  Losses: {perf.get('losing_trades', 0)}  |  "
              f"Profit: ${perf.get('gross_profit', 0):.2f}  |  Loss: ${perf.get('gross_loss', 0):.2f}")
        
        # Open Positions
        print("\n📋 OPEN POSITIONS")
        print("-" * 70)
        if self.positions:
            print(f"  {'ID':<10} {'Dir':<6} {'Size':<8} {'Entry Z':<10} {'Unrealized':<12}")
            print(f"  {'-'*10} {'-'*6} {'-'*8} {'-'*10} {'-'*12}")
            for pos in self.positions:
                print(f"  {pos.get('id', ''):<10} {pos.get('direction', ''):<6} "
                      f"{pos.get('size', ''):<8} {pos.get('entry_z', ''):<10} "
                      f"{pos.get('unrealized_pnl', ''):<12}")
        else:
            print("  No open positions")
        
        # Recent Trades
        print("\n🔄 RECENT TRADES")
        print("-" * 70)
        if self.recent_trades:
            for trade in self.recent_trades[-3:]:  # Last 3 trades
                pnl = trade.get('net_pnl', 0)
                pnl_str = f"${pnl:+.2f}"
                print(f"  {trade.get('direction', ''):<6} {pnl_str:<12} "
                      f"Entry Z={trade.get('entry_zscore', 0):.2f}  "
                      f"Exit: {trade.get('close_reason', '')}")
        else:
            print("  No trades yet")
        
        # Statistics
        print("\n📈 STATISTICS")
        print("-" * 70)
        print(f"  Updates: {self.updates}  |  Signals: {self.signals_generated}  |  "
              f"Orders: {self.orders_executed}  |  Last: {self.last_update.strftime('%H:%M:%S') if self.last_update else 'N/A'}")
        
        # Footer
        print("\n" + "─" * 70)
        print("Press Ctrl+C to stop | Auto-refresh every 10 seconds")
        print("─" * 70)
    
    def show_trade_notification(self, order, position=None):
        """Show trade execution notification"""
        
        if order.action in ['BUY_SPREAD', 'SELL_SPREAD']:
            print(f"\n  ✅ OPENED: {order.action} @ Z={order.zscore:.2f}, "
                  f"Cost=${order.total_cost:.2f}")
        else:
            pnl = position.realized_pnl if position else 0
            print(f"\n  {'✅' if pnl > 0 else '❌'} CLOSED: {order.action}, "
                  f"P&L=${pnl:.2f}")
    
    def show_signal(self, signal):
        """Show new signal notification"""
        
        action = signal.get('action', 'HOLD')
        if action != 'HOLD':
            zscore = signal.get('zscore', 0)
            correlation = signal.get('correlation', 0)
            print(f"\n  📊 SIGNAL: {action} @ Z={zscore:.2f}, Corr={correlation:.2f}")
            self.signals_generated += 1
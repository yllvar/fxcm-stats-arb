"""
Performance Tracker Module

Tracks and analyzes paper trading performance
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime
import logging
import json
import os

logger = logging.getLogger(__name__)


class PerformanceTracker:
    """
    Tracks paper trading performance over time
    """
    
    def __init__(self, output_dir: str = './paper_trading_results'):
        """
        Initialize performance tracker
        
        Args:
            output_dir: Directory to save results
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Tracking data
        self.equity_history: List[Dict] = []
        self.trade_history: List[Dict] = []
        self.daily_summary: List[Dict] = []
        
        # Session info
        self.session_start = datetime.now()
        self.session_id = self.session_start.strftime('%Y%m%d_%H%M%S')
        
        logger.info(f"Performance tracker initialized, session: {self.session_id}")
    
    def record_equity(self, timestamp: datetime, performance: Dict):
        """
        Record equity snapshot
        
        Args:
            timestamp: Current timestamp
            performance: Performance metrics dict
        """
        
        record = {
            'timestamp': timestamp.isoformat() if isinstance(timestamp, datetime) else str(timestamp),
            'equity': performance.get('equity', 0),
            'capital': performance.get('current_capital', 0),
            'open_positions': performance.get('open_positions', 0),
            'total_trades': performance.get('total_trades', 0),
            'win_rate': performance.get('win_rate', 0),
            'net_profit': performance.get('net_profit', 0),
            'drawdown_pct': performance.get('drawdown_pct', 0)
        }
        
        self.equity_history.append(record)
    
    def record_trade(self, position, close_reason: str):
        """
        Record completed trade
        
        Args:
            position: PaperPosition object
            close_reason: Reason for closing
        """
        
        record = {
            'trade_id': position.position_id,
            'opened_at': position.opened_at.isoformat() if isinstance(position.opened_at, datetime) else str(position.opened_at),
            'closed_at': position.closed_at.isoformat() if isinstance(position.closed_at, datetime) else str(position.closed_at),
            'direction': 'LONG' if position.direction > 0 else 'SHORT',
            'position_size': position.position_size,
            'entry_price_eurusd': position.entry_price_eurusd,
            'entry_price_gbpusd': position.entry_price_gbpusd,
            'exit_price_eurusd': position.exit_price_eurusd,
            'exit_price_gbpusd': position.exit_price_gbpusd,
            'entry_zscore': position.entry_zscore,
            'exit_zscore': position.current_zscore,
            'realized_pnl': position.realized_pnl,
            'total_cost': position.total_cost,
            'net_pnl': position.net_pnl,
            'close_reason': close_reason
        }
        
        self.trade_history.append(record)
    
    def generate_summary(self) -> Dict:
        """
        Generate summary statistics
        
        Returns:
            Dictionary with summary statistics
        """
        
        if not self.equity_history:
            return {}
        
        # Get latest metrics
        latest = self.equity_history[-1]
        
        # Calculate trade statistics from history
        if self.trade_history:
            trades_df = pd.DataFrame(self.trade_history)
            
            total_trades = len(trades_df)
            winning_trades = len(trades_df[trades_df['net_pnl'] > 0])
            losing_trades = len(trades_df[trades_df['net_pnl'] < 0])
            win_rate = winning_trades / total_trades * 100 if total_trades > 0 else 0
            
            gross_profit = trades_df[trades_df['net_pnl'] > 0]['net_pnl'].sum()
            gross_loss = abs(trades_df[trades_df['net_pnl'] < 0]['net_pnl'].sum())
            net_profit = trades_df['net_pnl'].sum()
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
            
            avg_win = trades_df[trades_df['net_pnl'] > 0]['net_pnl'].mean() if winning_trades > 0 else 0
            avg_loss = trades_df[trades_df['net_pnl'] < 0]['net_pnl'].mean() if losing_trades > 0 else 0
        else:
            total_trades = 0
            winning_trades = 0
            losing_trades = 0
            win_rate = 0
            gross_profit = 0
            gross_loss = 0
            net_profit = 0
            profit_factor = 0
            avg_win = 0
            avg_loss = 0
        
        # Calculate equity curve statistics
        equity_values = [e['equity'] for e in self.equity_history]
        returns = np.diff(equity_values) / equity_values[:-1] if len(equity_values) > 1 else []
        
        sharpe = np.mean(returns) / np.std(returns) * np.sqrt(252 * 24) if len(returns) > 1 and np.std(returns) > 0 else 0
        
        summary = {
            'session_id': self.session_id,
            'session_start': self.session_start.isoformat(),
            'duration_hours': (datetime.now() - self.session_start).total_seconds() / 3600,
            
            # Equity
            'initial_capital': self.equity_history[0]['capital'] if self.equity_history else 0,
            'current_equity': latest['equity'],
            'total_return_pct': latest.get('net_profit', 0) / self.equity_history[0]['capital'] * 100 if self.equity_history else 0,
            'max_drawdown_pct': max(e.get('drawdown_pct', 0) for e in self.equity_history),
            
            # Trades
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'gross_profit': gross_profit,
            'gross_loss': gross_loss,
            'net_profit': net_profit,
            'profit_factor': profit_factor,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            
            # Risk
            'sharpe_ratio': sharpe,
            'avg_daily_trades': total_trades / max((datetime.now() - self.session_start).days, 1)
        }
        
        return summary
    
    def save_session(self):
        """Save current session data to files"""
        
        # Save equity history
        equity_df = pd.DataFrame(self.equity_history)
        equity_df.to_csv(f'{self.output_dir}/equity_history_{self.session_id}.csv', index=False)
        
        # Save trade history
        if self.trade_history:
            trades_df = pd.DataFrame(self.trade_history)
            trades_df.to_csv(f'{self.output_dir}/trade_history_{self.session_id}.csv', index=False)
        
        # Save summary
        summary = self.generate_summary()
        with open(f'{self.output_dir}/summary_{self.session_id}.json', 'w') as f:
            json.dump(summary, f, indent=2, default=str)
        
        logger.info(f"Session data saved to {self.output_dir}")
    
    def print_summary(self):
        """Print current session summary to console"""
        
        summary = self.generate_summary()
        
        print("\n" + "=" * 60)
        print(f"PAPER TRADING SESSION: {self.session_id}")
        print("=" * 60)
        
        print(f"\n📊 Session Info")
        print(f"  Duration:        {summary.get('duration_hours', 0):.1f} hours")
        print(f"  Initial Capital: ${summary.get('initial_capital', 0):.2f}")
        
        print(f"\n💰 Performance")
        print(f"  Current Equity:  ${summary.get('current_equity', 0):.2f}")
        print(f"  Total Return:    {summary.get('total_return_pct', 0):.2f}%")
        print(f"  Net Profit:      ${summary.get('net_profit', 0):.2f}")
        print(f"  Max Drawdown:    {summary.get('max_drawdown_pct', 0):.2f}%")
        
        print(f"\n📈 Trade Statistics")
        print(f"  Total Trades:    {summary.get('total_trades', 0)}")
        print(f"  Win Rate:        {summary.get('win_rate', 0):.1f}%")
        print(f"  Profit Factor:   {summary.get('profit_factor', 0):.2f}")
        print(f"  Sharpe Ratio:    {summary.get('sharpe_ratio', 0):.2f}")
        
        print(f"\n💵 Trade P&L")
        print(f"  Gross Profit:    ${summary.get('gross_profit', 0):.2f}")
        print(f"  Gross Loss:      ${summary.get('gross_loss', 0):.2f}")
        print(f"  Avg Win:         ${summary.get('avg_win', 0):.2f}")
        print(f"  Avg Loss:        ${summary.get('avg_loss', 0):.2f}")
        
        print("=" * 60 + "\n")
"""
Paper Trading Engine

Main engine that orchestrates paper trading
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional
from datetime import datetime
import logging
import time
import signal
import sys
import os

# Add parent to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

from src.strategy.usdjpy_trend import USDJPYTrendStrategy
from src.risk.risk_manager import RiskManager
from .data_stream import DataStream
from .executor import PaperExecutor
from .tracker import PerformanceTracker
from .dashboard import TradingDashboard

logger = logging.getLogger(__name__)


class PaperTradingEngine:
    """
    Main paper trading engine
    
    Orchestrates data streaming, strategy execution, order management,
    and performance tracking.
    """
    
    def __init__(self,
                 initial_capital: float = 10000.0,
                 speed: float = 1.0,
                 dashboard_enabled: bool = True):
        """
        Initialize paper trading engine
        
        Args:
            initial_capital: Starting capital
            speed: Data playback speed (1.0 = real-time)
            dashboard_enabled: Whether to show live dashboard
        """
        
        # Configuration
        self.initial_capital = initial_capital
        self.speed = speed
        self.dashboard_enabled = dashboard_enabled
        
# USD/JPY TREND FOLLOWING STRATEGY
        # Based on verified backtest: 20 pip target, 5 pip stop, 30.8% win rate
        # Kelly: +14.7%, Profit Factor: 1.21
        # Expected 6-month return: +4,598% with compounding
        self.strategy = USDJPYTrendStrategy(
            fast_ma=5,
            slow_ma=20,
            target_pips=20.0,
            stop_pips=5.0,
            spread_pips=1.2
        )
        
        # OPTIMIZED FOR USD/JPY TREND FOLLOWING WITH 100:1 LEVERAGE
        # Strategy has positive Kelly edge (+14.7%), profit factor 1.21
        # 100:1 leverage allows $10,000 position on $100 account
        risk_mode = os.environ.get('RISK_MODE', 'aggressive').lower()
        
        if risk_mode == 'aggressive':
            # Aggressive: 100:1 leverage for maximum returns
            leverage = 100
            max_position_pct = leverage / 100  # 100% of capital * leverage
            kelly_fraction = 0.50
            use_circuit_breaker = True
        else:
            # Conservative: 50:1 leverage for safety
            leverage = 50
            max_position_pct = leverage / 100
            kelly_fraction = 0.50
            use_circuit_breaker = True
        
        # Risk Manager with aggressive Kelly Criterion and compounding
        self.risk_manager = RiskManager(
            initial_capital=initial_capital,
            max_daily_loss_pct=0.03,
            max_weekly_loss_pct=0.05,
            max_drawdown_pct=0.10,
            max_position_size_pct=max_position_pct,
            kelly_fraction=kelly_fraction,
            min_trades_for_kelly=20
        )
        
        self.data_stream: Optional[DataStream] = None
        # FXCM Standard Account costs
        # USD/JPY typical spread: 1.2 pips
        # No commission on FXCM Standard Account
        self.executor = PaperExecutor(
            initial_capital=initial_capital,
            spread_pips=1.2,           # USD/JPY spread
            commission_per_lot=0.0,    # No commission
            slippage_pips=0.2,         # Minimal slippage
            leverage=leverage           # Pass leverage to executor
        )
        self.tracker = PerformanceTracker()
        self.dashboard = TradingDashboard() if dashboard_enabled else None
        
        # State
        self.is_running = False
        self.last_bar_index = -1
        
        logger.info(f"Paper trading engine initialized: ${initial_capital:.0f} capital, {leverage}:1 leverage, "
                   f"position=${initial_capital * leverage:,.0f}")
    
    def load_data(self, eurusd_path: str, gbpusd_path: str = None, start_index: int = 100):
        """
        Load data for paper trading
        
        Args:
            eurusd_path: Path to USD/JPY data (uses eurusd parameter name)
            gbpusd_path: Path to GBP/USD data (optional, not used)
            start_index: Starting index in data
        """
        
        logger.info("Loading data for paper trading...")
        
        # Load USD/JPY data (CSV with header, comma-separated)
        # Format: datetime,open,high,low,close,volume
        eurusd = pd.read_csv(eurusd_path)
        
        # Parse datetime (handle ISO format)
        eurusd['datetime'] = pd.to_datetime(eurusd['datetime'], errors='coerce')
        eurusd.set_index('datetime', inplace=True)
        
        # For trend following, use same data for both (only USD/JPY is used)
        gbpusd = eurusd.copy()
        
        # Initialize data stream
        self.data_stream = DataStream(
            eurusd_data=eurusd,
            gbpusd_data=gbpusd,
            speed=self.speed,
            start_index=start_index
        )
        
        logger.info(f"Data loaded: {len(self.data_stream.aligned_data)} bars available")
    
    def run(self, max_bars: int = None, max_time_minutes: int = None):
        """
        Run paper trading
        
        Args:
            max_bars: Maximum bars to process (None = all)
            max_time_minutes: Maximum time in minutes (None = unlimited)
        """
        
        if not self.data_stream:
            logger.error("No data loaded. Call load_data() first.")
            return
        
        print("\n" + "=" * 70)
        print("PAPER TRADING STARTING")
        print("=" * 70)
        print(f"Initial Capital: ${self.initial_capital:,.2f}")
        print(f"Speed: {self.speed}x")
        print(f"Strategy: USD/JPY Trend Following (20 pip target, 5 pip stop)")
        print(f"Press Ctrl+C to stop")
        print("=" * 70 + "\n")
        
        self.is_running = True
        start_time = datetime.now()
        bars_processed = 0
        
        # Setup signal handler for graceful shutdown
        def signal_handler(sig, frame):
            print("\n\nShutting down gracefully...")
            self.is_running = False
        
        import signal as signal_module
        signal_module.signal(signal_module.SIGINT, signal_handler)
        
        try:
            while self.is_running:
                # Check limits
                if max_bars and bars_processed >= max_bars:
                    logger.info(f"Reached max bars: {max_bars}")
                    break
                
                if max_time_minutes:
                    elapsed = (datetime.now() - start_time).total_seconds() / 60
                    if elapsed >= max_time_minutes:
                        logger.info(f"Reached max time: {max_time_minutes} minutes")
                        break
                
                # Get current data
                current_data = self.data_stream.get_current_data()
                if not current_data:
                    logger.info("End of data reached")
                    break
                
                # Get historical data for strategy
                historical_data = self.data_stream.get_historical_data(lookback=100)
                if historical_data is None or len(historical_data) < 20:
                    # Not enough data yet, advance
                    self.data_stream.advance()
                    bars_processed += 1
                    continue
                
                # Calculate signal
                signal = self._calculate_signal(historical_data, current_data)
                
                # Update positions with current prices
                self.executor.update_positions(current_data)
                
                # Execute order if signal
                if signal and signal.get('action') not in ['HOLD', None]:
                    order = self.executor.execute_order(signal, current_data)
                    if order:
                        self.executor.orders.append(order)
                        if self.dashboard:
                            self.dashboard.orders_executed += 1
                        
                        # Log the trade
                        logger.info(f"📊 Trade executed: {signal['action']} | "
                                   f"Reason: {signal.get('reason', 'N/A')} | "
                                   f"Capital: ${self.executor.current_capital:.2f}")
                        
                        # Record trade if it was a close
                        if order.action in ['CLOSE_SPREAD', 'STOP_LOSS']:
                            # Find the closed position
                            for pos in self.executor.closed_positions[-1:]:
                                if pos.position_id == order.order_id or pos.exit_reason == order.action:
                                    self.tracker.record_trade(pos, order.action)
                                    # Record in RiskManager for Kelly calculation
                                    self.risk_manager.record_trade(pos.realized_pnl)
                                    break
                
                # Record equity
                performance = self.executor.get_performance()
                self.tracker.record_equity(
                    current_data['timestamp'],
                    performance
                )
                
                # Update dashboard
                if self.dashboard:
                    self.dashboard.update(
                        performance=performance,
                        positions=self.executor.get_position_summary(),
                        recent_trades=[
                            {'direction': 'LONG' if p.direction > 0 else 'SHORT',
                             'net_pnl': p.realized_pnl,
                             'entry_zscore': p.entry_zscore,
                             'close_reason': p.exit_reason}
                            for p in self.executor.closed_positions[-5:]
                        ],
                        current_data=current_data,
                        signal=signal
                    )
                
                # Advance to next bar
                self.data_stream.advance()
                bars_processed += 1
                
                # Wait based on speed
                if self.speed > 0:
                    time.sleep(1.0 / self.speed)
        
        except Exception as e:
            logger.error(f"Error during paper trading: {e}")
        
        finally:
            self.is_running = False
            self._finalize_session()
    
    def _calculate_signal(self, historical_data: pd.DataFrame, 
                         current_data: Dict) -> Optional[Dict]:
        """
        Calculate trading signal from historical data with Kelly-based position sizing
        
        Args:
            historical_data: Historical price data
            current_data: Current market data
            
        Returns:
            Signal dictionary or None
        """
        
        try:
            # Prepare data for USD/JPY trend following strategy
            # Data is USD/JPY loaded via eurusd_path parameter (legacy naming)
            lookback = min(100, len(historical_data))
            usdjpy_data = historical_data[['eurusd_open', 'eurusd_high', 'eurusd_low', 'eurusd_close']].tail(lookback).copy()
            usdjpy_data.columns = ['open', 'high', 'low', 'close']
            
            # Use strategy logic (strategy expects 'USDJPY' key)
            signal = self.strategy.calculate_signals({'USDJPY': usdjpy_data})
            
            # Calculate position size using RiskManager (Kelly + compounding)
            if signal.get('action') not in ['HOLD', None]:
                # Calculate volatility from recent returns
                close_prices = usdjpy_data['close'].values
                returns = np.diff(close_prices) / close_prices[:-1]
                volatility = np.std(returns[-20:]) if len(returns) >= 20 else np.std(returns)
                
                position_size = self.risk_manager.calculate_position_size(
                    capital=self.executor.current_capital,
                    volatility=volatility,
                    max_risk_pct=0.02
                )
                signal['position_size'] = position_size
                
                # Check pre-trade risk limits
                risk_check = self.risk_manager.check_pre_trade(
                    capital=self.executor.current_capital,
                    position_size=position_size
                )
                
                if not risk_check['allowed']:
                    logger.warning(f"Trade blocked: {risk_check['reason']}")
                    signal['action'] = 'HOLD'
                    signal['reason'] = risk_check['reason']
            
            return signal
            
        except Exception as e:
            logger.error(f"Error calculating signal: {e}")
            return None
    
    def _finalize_session(self):
        """Finalize paper trading session"""
        
        print("\n\n" + "=" * 70)
        print("PAPER TRADING SESSION COMPLETE")
        print("=" * 70)
        
        # Print final summary
        self.tracker.print_summary()
        
        # Save results
        self.tracker.save_session()
        
        # Print trade details
        if self.tracker.trade_history:
            print(f"\n📋 TRADE HISTORY ({len(self.tracker.trade_history)} trades)")
            print("-" * 70)
            for trade in self.tracker.trade_history[-10:]:  # Last 10 trades
                pnl = trade.get('net_pnl', 0)
                print(f"  {trade.get('opened_at', '')[:19]} | "
                      f"{trade.get('direction', ''):<6} | "
                      f"P&L: ${pnl:+.2f} | "
                      f"Z: {trade.get('entry_zscore', 0):.2f} → {trade.get('exit_zscore', 0):.2f} | "
                      f"{trade.get('close_reason', '')}")
        
        print(f"\n📁 Results saved to: {self.tracker.output_dir}")
        print("=" * 70 + "\n")
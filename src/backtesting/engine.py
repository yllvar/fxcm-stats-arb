"""
Production-Ready Backtesting Engine

Features:
- Realistic transaction costs and slippage
- Position sizing based on risk
- Comprehensive performance metrics
- Detailed trade logging
- Equity curve tracking
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class Trade:
    """Individual trade record"""
    
    # Entry details
    entry_time: datetime
    entry_price_eurusd: float
    entry_price_gbpusd: float
    entry_zscore: float
    entry_correlation: float
    
    # Exit details
    exit_time: Optional[datetime] = None
    exit_price_eurusd: Optional[float] = None
    exit_price_gbpusd: Optional[float] = None
    exit_zscore: Optional[float] = None
    exit_reason: str = ""
    
    # Position details
    position_size: float = 0.1  # Percentage of capital
    direction: int = 0  # 1 = long spread, -1 = short spread
    
    # P&L details
    pnl_eurusd: float = 0.0
    pnl_gbpusd: float = 0.0
    pnl_spread: float = 0.0
    pnl_total: float = 0.0
    pnl_pips: float = 0.0
    
    # Costs
    transaction_cost: float = 0.0
    slippage_cost: float = 0.0
    
    # Metrics
    holding_period_hours: int = 0
    max_favorable: float = 0.0  # Maximum favorable excursion
    max_adverse: float = 0.0    # Maximum adverse excursion
    
    @property
    def is_winner(self) -> bool:
        return self.pnl_total > 0
    
    @property
    def net_pnl(self) -> float:
        return self.pnl_total - self.transaction_cost - self.slippage_cost


@dataclass
class BacktestConfig:
    """Backtest configuration"""
    
    # Initial settings
    initial_capital: float = 10000.0
    
    # Position sizing
    position_size_pct: float = 0.10  # 10% per position
    max_positions: int = 2
    
    # Transaction costs (FXCM Standard Account - realistic values)
    spread_pips: float = 1.0  # EUR/USD typical spread: 0.7-1.3 pips
    commission_per_lot: float = 0.0  # No commission on Standard Account
    slippage_pips: float = 0.3  # Minimal slippage on H1 timeframe
    
    # Risk limits
    max_daily_loss_pct: float = 0.03
    max_drawdown_pct: float = 0.10
    stop_loss_zscore: float = 3.0
    
    # Strategy parameters
    lookback_period: int = 15
    entry_threshold: float = 2.2
    exit_threshold: float = 0.4
    min_correlation: float = 0.65


@dataclass
class BacktestResult:
    """Comprehensive backtest results"""
    
    # Trade statistics
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    
    # P&L statistics
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    net_profit: float = 0.0
    profit_factor: float = 0.0
    
    # Risk metrics
    max_drawdown: float = 0.0
    max_drawdown_pct: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    calmar_ratio: float = 0.0
    
    # Trade metrics
    avg_win: float = 0.0
    avg_loss: float = 0.0
    largest_win: float = 0.0
    largest_loss: float = 0.0
    avg_holding_period: float = 0.0
    
    # Cost analysis
    total_transaction_costs: float = 0.0
    total_slippage_costs: float = 0.0
    total_commissions: float = 0.0
    
    # Time series
    equity_curve: List[float] = field(default_factory=list)
    drawdown_curve: List[float] = field(default_factory=list)
    trades: List[Trade] = field(default_factory=list)


class BacktestEngine:
    """
    Production-ready backtesting engine for statistical arbitrage
    """
    
    def __init__(self, config: BacktestConfig = None):
        """
        Initialize backtest engine
        
        Args:
            config: Backtest configuration
        """
        self.config = config or BacktestConfig()
        self.reset()
    
    def reset(self):
        """Reset engine state"""
        self.capital = self.config.initial_capital
        self.peak_capital = self.config.initial_capital
        self.positions: List[Trade] = []
        self.closed_trades: List[Trade] = []
        self.daily_pnl = 0.0
        self.last_date = None
    
    def run(self, 
            eurusd_data: pd.DataFrame, 
            gbpusd_data: pd.DataFrame,
            strategy_params: Dict = None) -> BacktestResult:
        """
        Run backtest on historical data
        
        Args:
            eurusd_data: EUR/USD OHLCV data
            gbpusd_data: GBP/USD OHLCV data
            strategy_params: Strategy parameters (optional)
            
        Returns:
            BacktestResult with comprehensive metrics
        """
        
        logger.info("Starting backtest...")
        
        # Reset state
        self.reset()
        
        # Merge data
        df = self._merge_data(eurusd_data, gbpusd_data)
        
        if df is None or len(df) < self.config.lookback_period + 10:
            logger.error("Insufficient data for backtest")
            return BacktestResult()
        
        # Calculate indicators
        df = self._calculate_indicators(df)
        
        # Initialize tracking
        equity_curve = [self.capital]
        drawdown_curve = [0.0]
        
        # Main backtest loop
        for i in range(self.config.lookback_period, len(df)):
            current_bar = df.iloc[i]
            timestamp = current_bar.name if isinstance(current_bar.name, datetime) else df.index[i]
            
            # Check for new day (reset daily P&L)
            if self.last_date is None or timestamp.date() != self.last_date:
                self.daily_pnl = 0.0
                self.last_date = timestamp.date()
            
            # Check exit conditions for open positions
            self._check_exits(current_bar, timestamp, df, i)
            
            # Check entry conditions
            if len(self.positions) < self.config.max_positions:
                signal = self._check_entry(current_bar, timestamp, df, i)
                if signal:
                    self._open_position(signal, current_bar, timestamp)
            
            # Update equity curve
            current_equity = self._calculate_equity(current_bar)
            equity_curve.append(current_equity)
            
            # Update drawdown
            if current_equity > self.peak_capital:
                self.peak_capital = current_equity
            current_dd = (self.peak_capital - current_equity) / self.peak_capital
            drawdown_curve.append(current_dd)
        
        # Close any remaining positions
        if self.positions:
            last_bar = df.iloc[-1]
            last_time = df.index[-1]
            for position in self.positions[:]:
                self._close_position(position, last_bar, last_time, "End of backtest")
        
        # Calculate results
        result = self._calculate_results(equity_curve, drawdown_curve)
        
        logger.info(f"Backtest complete: {result.total_trades} trades, "
                   f"Win rate: {result.win_rate:.1%}, "
                   f"Net profit: ${result.net_profit:.2f}")
        
        return result
    
    def _merge_data(self, eurusd: pd.DataFrame, gbpusd: pd.DataFrame) -> Optional[pd.DataFrame]:
        """Merge EUR/USD and GBP/USD data"""
        
        try:
            # Ensure datetime index
            if 'datetime' in eurusd.columns:
                eurusd = eurusd.set_index('datetime')
            if 'datetime' in gbpusd.columns:
                gbpusd = gbpusd.set_index('datetime')
            
            # Merge on index
            df = pd.merge(
                eurusd[['open', 'high', 'low', 'close', 'volume']].add_prefix('eurusd_'),
                gbpusd[['open', 'high', 'low', 'close', 'volume']].add_prefix('gbpusd_'),
                left_index=True,
                right_index=True,
                how='inner'
            )
            
            return df
            
        except Exception as e:
            logger.error(f"Error merging data: {e}")
            return None
    
    def _calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate technical indicators"""
        
        # Returns
        df['eurusd_return'] = df['eurusd_close'].pct_change()
        df['gbpusd_return'] = df['gbpusd_close'].pct_change()
        
        # Spread
        df['spread'] = df['eurusd_return'] - df['gbpusd_return']
        
        # Rolling statistics
        df['spread_mean'] = df['spread'].rolling(self.config.lookback_period).mean()
        df['spread_std'] = df['spread'].rolling(self.config.lookback_period).std()
        
        # Z-score
        df['zscore'] = (df['spread'] - df['spread_mean']) / df['spread_std']
        
        # Correlation
        df['correlation'] = df['eurusd_return'].rolling(
            self.config.lookback_period
        ).corr(df['gbpusd_return'])
        
        # Volatility for position sizing
        df['volatility'] = df['spread'].rolling(self.config.lookback_period).std()
        
        return df.dropna()
    
    def _check_entry(self, bar: pd.Series, timestamp: datetime, 
                     df: pd.DataFrame, idx: int) -> Optional[Dict]:
        """Check for entry signal"""
        
        zscore = bar.get('zscore', 0)
        correlation = bar.get('correlation', 0)
        volatility = bar.get('volatility', 0)
        
        # Check correlation threshold
        if np.isnan(correlation) or correlation < self.config.min_correlation:
            return None
        
        # Check daily loss limit
        daily_loss_limit = -self.config.max_daily_loss_pct * self.capital
        if self.daily_pnl < daily_loss_limit:
            return None
        
        # Check for entry
        if zscore < -self.config.entry_threshold:
            return {
                'direction': 1,  # Long spread
                'zscore': zscore,
                'correlation': correlation,
                'volatility': volatility,
                'reason': f'Z-score {zscore:.2f} below threshold'
            }
        elif zscore > self.config.entry_threshold:
            return {
                'direction': -1,  # Short spread
                'zscore': zscore,
                'correlation': correlation,
                'volatility': volatility,
                'reason': f'Z-score {zscore:.2f} above threshold'
            }
        
        return None
    
    def _open_position(self, signal: Dict, bar: pd.Series, timestamp: datetime):
        """Open a new position"""
        
        # Calculate position size
        position_size = self._calculate_position_size(signal['volatility'])
        
        # Calculate costs
        spread_cost = self.config.spread_pips / 10000
        slippage_cost = self.config.slippage_pips / 10000
        commission = self.config.commission_per_lot / 100000  # Convert to price
        
        # Create trade
        trade = Trade(
            entry_time=timestamp,
            entry_price_eurusd=bar['eurusd_close'],
            entry_price_gbpusd=bar['gbpusd_close'],
            entry_zscore=signal['zscore'],
            entry_correlation=signal['correlation'],
            direction=signal['direction'],
            position_size=position_size,
            transaction_cost=(spread_cost + commission) * position_size * self.capital,
            slippage_cost=slippage_cost * position_size * self.capital
        )
        
        self.positions.append(trade)
        
        # Deduct costs from capital
        cost = trade.transaction_cost + trade.slippage_cost
        self.capital -= cost
        self.daily_pnl -= cost
        
        logger.debug(f"Opened position: {signal['direction']} at z-score {signal['zscore']:.2f}")
    
    def _check_exits(self, bar: pd.Series, timestamp: datetime, 
                     df: pd.DataFrame, idx: int):
        """Check exit conditions for all positions"""
        
        zscore = bar.get('zscore', 0)
        
        for position in self.positions[:]:
            should_exit = False
            exit_reason = ""
            
            # Check stop loss
            if position.direction == 1 and zscore < -self.config.stop_loss_zscore:
                should_exit = True
                exit_reason = "Stop loss"
            elif position.direction == -1 and zscore > self.config.stop_loss_zscore:
                should_exit = True
                exit_reason = "Stop loss"
            
            # Check take profit
            elif position.direction == 1 and zscore > -self.config.exit_threshold:
                should_exit = True
                exit_reason = "Take profit"
            elif position.direction == -1 and zscore < self.config.exit_threshold:
                should_exit = True
                exit_reason = "Take profit"
            
            if should_exit:
                self._close_position(position, bar, timestamp, exit_reason)
    
    def _close_position(self, position: Trade, bar: pd.Series, 
                        timestamp: datetime, reason: str):
        """Close a position"""
        
        # Update exit details
        position.exit_time = timestamp
        position.exit_price_eurusd = bar['eurusd_close']
        position.exit_price_gbpusd = bar['gbpusd_close']
        position.exit_zscore = bar.get('zscore', 0)
        position.exit_reason = reason
        
        # Calculate P&L
        eurusd_return = (position.exit_price_eurusd - position.entry_price_eurusd) / position.entry_price_eurusd
        gbpusd_return = (position.exit_price_gbpusd - position.entry_price_gbpusd) / position.entry_price_gbpusd
        
        if position.direction == 1:
            # Long spread: long EUR/USD, short GBP/USD
            position.pnl_eurusd = eurusd_return * position.position_size * self.capital
            position.pnl_gbpusd = -gbpusd_return * position.position_size * self.capital
        else:
            # Short spread: short EUR/USD, long GBP/USD
            position.pnl_eurusd = -eurusd_return * position.position_size * self.capital
            position.pnl_gbpusd = gbpusd_return * position.position_size * self.capital
        
        position.pnl_spread = position.pnl_eurusd + position.pnl_gbpusd
        position.pnl_total = position.pnl_spread
        
        # Calculate holding period
        if position.entry_time and position.exit_time:
            delta = position.exit_time - position.entry_time
            position.holding_period_hours = int(delta.total_seconds() / 3600)
        
        # Update capital
        self.capital += position.pnl_total
        self.daily_pnl += position.pnl_total
        
        # Move to closed trades
        self.positions.remove(position)
        self.closed_trades.append(position)
        
        logger.debug(f"Closed position: P&L=${position.pnl_total:.2f}, Reason={reason}")
    
    def _calculate_position_size(self, volatility: float) -> float:
        """Calculate position size based on volatility"""
        
        # Base position size
        base_size = self.config.position_size_pct
        
        # Volatility adjustment (optional)
        if volatility > 0:
            # Reduce size in high volatility
            vol_factor = min(1.0, 0.01 / volatility)  # Target 1% daily vol
            adjusted_size = base_size * vol_factor
        else:
            adjusted_size = base_size
        
        return min(adjusted_size, self.config.position_size_pct)
    
    def _calculate_equity(self, bar: pd.Series) -> float:
        """Calculate current equity including open positions"""
        
        equity = self.capital
        
        # Add unrealized P&L from open positions
        for position in self.positions:
            eurusd_return = (bar['eurusd_close'] - position.entry_price_eurusd) / position.entry_price_eurusd
            gbpusd_return = (bar['gbpusd_close'] - position.entry_price_gbpusd) / position.entry_price_gbpusd
            
            if position.direction == 1:
                unrealized = (eurusd_return - gbpusd_return) * position.position_size * self.capital
            else:
                unrealized = (-eurusd_return + gbpusd_return) * position.position_size * self.capital
            
            equity += unrealized
        
        return equity
    
    def _calculate_results(self, equity_curve: List[float], 
                          drawdown_curve: List[float]) -> BacktestResult:
        """Calculate comprehensive backtest results"""
        
        if not self.closed_trades:
            return BacktestResult(
                equity_curve=equity_curve,
                drawdown_curve=drawdown_curve
            )
        
        # Basic trade statistics
        total_trades = len(self.closed_trades)
        winning_trades = sum(1 for t in self.closed_trades if t.is_winner)
        losing_trades = total_trades - winning_trades
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # P&L statistics
        gross_profit = sum(t.pnl_total for t in self.closed_trades if t.is_winner)
        gross_loss = abs(sum(t.pnl_total for t in self.closed_trades if not t.is_winner))
        net_profit = gross_profit - gross_loss
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Trade metrics
        wins = [t for t in self.closed_trades if t.is_winner]
        losses = [t for t in self.closed_trades if not t.is_winner]
        
        avg_win = np.mean([t.pnl_total for t in wins]) if wins else 0
        avg_loss = np.mean([t.pnl_total for t in losses]) if losses else 0
        largest_win = max([t.pnl_total for t in wins], default=0)
        largest_loss = min([t.pnl_total for t in losses], default=0)
        avg_holding = np.mean([t.holding_period_hours for t in self.closed_trades])
        
        # Cost analysis
        total_transaction_costs = sum(t.transaction_cost for t in self.closed_trades)
        total_slippage_costs = sum(t.slippage_cost for t in self.closed_trades)
        total_commissions = total_transaction_costs  # Simplified
        
        # Risk metrics
        equity_array = np.array(equity_curve)
        peak = np.maximum.accumulate(equity_array)
        drawdowns = (peak - equity_array) / peak
        max_drawdown_pct = np.max(drawdowns)
        max_drawdown = np.max(peak - equity_array)
        
        # Sharpe ratio (annualized)
        returns = np.diff(equity_array) / equity_array[:-1]
        if len(returns) > 1 and np.std(returns) > 0:
            sharpe = np.mean(returns) / np.std(returns) * np.sqrt(252 * 24)  # Hourly data
        else:
            sharpe = 0
        
        # Sortino ratio
        downside_returns = returns[returns < 0]
        if len(downside_returns) > 1 and np.std(downside_returns) > 0:
            sortino = np.mean(returns) / np.std(downside_returns) * np.sqrt(252 * 24)
        else:
            sortino = 0
        
        # Calmar ratio
        annual_return = (equity_curve[-1] / equity_curve[0] - 1) * 252 / len(equity_curve)
        calmar = annual_return / max_drawdown_pct if max_drawdown_pct > 0 else 0
        
        return BacktestResult(
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=win_rate,
            gross_profit=gross_profit,
            gross_loss=gross_loss,
            net_profit=net_profit,
            profit_factor=profit_factor,
            max_drawdown=max_drawdown,
            max_drawdown_pct=max_drawdown_pct,
            sharpe_ratio=sharpe,
            sortino_ratio=sortino,
            calmar_ratio=calmar,
            avg_win=avg_win,
            avg_loss=avg_loss,
            largest_win=largest_win,
            largest_loss=largest_loss,
            avg_holding_period=avg_holding,
            total_transaction_costs=total_transaction_costs,
            total_slippage_costs=total_slippage_costs,
            total_commissions=total_commissions,
            equity_curve=equity_curve,
            drawdown_curve=drawdown_curve,
            trades=self.closed_trades
        )
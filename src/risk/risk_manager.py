"""
Risk Manager Module

Handles position sizing (Kelly Criterion), risk limits, drawdown management,
and continuous compounding
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from collections import deque

logger = logging.getLogger(__name__)


class TradeHistory:
    """
    Tracks trade history for calculating win rate and average win/loss
    Used by Kelly Criterion for optimal position sizing
    """
    
    def __init__(self, max_trades: int = 100):
        """
        Initialize trade history tracker
        
        Args:
            max_trades: Maximum number of trades to keep in history (for rolling stats)
        """
        self.max_trades = max_trades
        self.trades: deque = deque(maxlen=max_trades)
        self.wins: int = 0
        self.losses: int = 0
        self.total_pnl: float = 0.0
        self.total_wins: float = 0.0
        self.total_losses: float = 0.0
        self.consecutive_losses: int = 0
        self.max_consecutive_losses: int = 0
        
    def add_trade(self, pnl: float) -> None:
        """
        Add a completed trade to history
        
        Args:
            pnl: Profit/loss from the trade (positive = win, negative = loss)
        """
        self.trades.append(pnl)
        self.total_pnl += pnl
        
        if pnl > 0:
            self.wins += 1
            self.total_wins += pnl
            self.consecutive_losses = 0
        else:
            self.losses += 1
            self.total_losses += abs(pnl)
            self.consecutive_losses += 1
            self.max_consecutive_losses = max(
                self.max_consecutive_losses, 
                self.consecutive_losses
            )
    
    @property
    def total_trades(self) -> int:
        """Total number of trades"""
        return len(self.trades)
    
    @property
    def win_rate(self) -> float:
        """
        Calculate win rate (0.0 to 1.0)
        
        Returns:
            Win rate as decimal (0.5 = 50%)
        """
        if self.total_trades == 0:
            return 0.5  # Assume 50% if no trades (neutral prior)
        return self.wins / self.total_trades
    
    @property
    def avg_win(self) -> float:
        """Average winning trade"""
        if self.wins == 0:
            return 0.0
        return self.total_wins / self.wins
    
    @property
    def avg_loss(self) -> float:
        """Average losing trade (positive value)"""
        if self.losses == 0:
            return 0.0
        return self.total_losses / self.losses
    
    @property
    def win_loss_ratio(self) -> float:
        """
        Calculate average win / average loss ratio
        
        Returns:
            Win/loss ratio (b in Kelly formula)
        """
        if self.avg_loss == 0:
            return 1.0  # Default to 1:1 if no losses
        return self.avg_win / self.avg_loss
    
    @property
    def profit_factor(self) -> float:
        """
        Calculate profit factor (total wins / total losses)
        
        Returns:
            Profit factor (>1.0 = profitable)
        """
        if self.total_losses == 0:
            return float('inf') if self.total_wins > 0 else 0.0
        return self.total_wins / self.total_losses
    
    def get_stats(self) -> Dict:
        """Get all trade statistics as dictionary"""
        return {
            'total_trades': self.total_trades,
            'wins': self.wins,
            'losses': self.losses,
            'win_rate': self.win_rate,
            'avg_win': self.avg_win,
            'avg_loss': self.avg_loss,
            'win_loss_ratio': self.win_loss_ratio,
            'profit_factor': self.profit_factor,
            'total_pnl': self.total_pnl,
            'consecutive_losses': self.consecutive_losses,
            'max_consecutive_losses': self.max_consecutive_losses
        }


class RiskManager:
    """
    Risk Manager for trading system
    
    Monitors risk metrics, enforces risk limits,
    and calculates Kelly-optimal position sizing with continuous compounding
    """
    
    def __init__(self,
                 max_daily_loss_pct: float = 0.03,
                 max_weekly_loss_pct: float = 0.05,
                 max_drawdown_pct: float = 0.10,
                 max_position_size_pct: float = 0.10,
                 initial_capital: float = 10000,
                 kelly_fraction: float = 0.50,
                 min_trades_for_kelly: int = 20):
        """
        Initialize risk manager
        
        Args:
            max_daily_loss_pct: Maximum daily loss as percentage of capital
            max_weekly_loss_pct: Maximum weekly loss as percentage of capital
            max_drawdown_pct: Maximum drawdown as percentage of peak capital
            max_position_size_pct: Maximum position size as percentage of capital
            initial_capital: Initial capital amount
            kelly_fraction: Fraction of Kelly to use (0.50 = half-Kelly)
            min_trades_for_kelly: Minimum trades before using Kelly (use fixed sizing before)
        """
        self.max_daily_loss_pct = max_daily_loss_pct
        self.max_weekly_loss_pct = max_weekly_loss_pct
        self.max_drawdown_pct = max_drawdown_pct
        self.max_position_size_pct = max_position_size_pct
        
        # Kelly Criterion settings
        self.kelly_fraction = kelly_fraction
        self.min_trades_for_kelly = min_trades_for_kelly
        
        # Tracking variables
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.peak_capital = initial_capital
        self.daily_pnl = 0.0
        self.weekly_pnl = 0.0
        self.last_reset_date = datetime.now().date()
        
        # Trade history for Kelly calculation
        self.trade_history = TradeHistory(max_trades=100)
        
        # Circuit breaker state
        self.circuit_breaker_active = False
        
        logger.info(f"Risk manager initialized with capital=${initial_capital}, "
                   f"Kelly fraction={kelly_fraction:.0%}")
    
    def check_pre_trade(self, capital: float, position_size: float) -> Dict:
        """
        Check if a trade is allowed based on risk limits
        
        Args:
            capital: Current capital
            position_size: Proposed position size as percentage
            
        Returns:
            Dictionary with allowed status and reason
        """
        
        # Update capital
        self.current_capital = capital
        
        # Check daily loss limit
        daily_loss_limit = -self.max_daily_loss_pct * capital
        if self.daily_pnl < daily_loss_limit:
            return {
                'allowed': False,
                'reason': f'Daily loss limit reached: ${self.daily_pnl:.2f} < ${daily_loss_limit:.2f}',
                'metric': 'daily_loss'
            }
        
        # Check weekly loss limit
        weekly_loss_limit = -self.max_weekly_loss_pct * capital
        if self.weekly_pnl < weekly_loss_limit:
            return {
                'allowed': False,
                'reason': f'Weekly loss limit reached: ${self.weekly_pnl:.2f} < ${weekly_loss_limit:.2f}',
                'metric': 'weekly_loss'
            }
        
        # Check drawdown
        current_drawdown = (self.peak_capital - capital) / self.peak_capital
        if current_drawdown > self.max_drawdown_pct:
            return {
                'allowed': False,
                'reason': f'Drawdown limit reached: {current_drawdown:.2%} > {self.max_drawdown_pct:.2%}',
                'metric': 'drawdown'
            }
        
        # Check position size
        if position_size > self.max_position_size_pct:
            return {
                'allowed': False,
                'reason': f'Position size {position_size:.2%} exceeds limit {self.max_position_size_pct:.2%}',
                'metric': 'position_size'
            }
        
        # All checks passed
        return {
            'allowed': True,
            'reason': 'Trade allowed',
            'metrics': {
                'daily_pnl': self.daily_pnl,
                'weekly_pnl': self.weekly_pnl,
                'drawdown': current_drawdown,
                'position_size': position_size
            }
        }
    
    def update_metrics(self, positions: List[Dict]):
        """
        Update risk metrics based on current positions
        
        Args:
            positions: List of open positions
        """
        
        # Calculate total unrealized P&L
        total_unrealized = sum(p.get('unrealized_pnl', 0) for p in positions)
        
        # Update peak capital
        potential_capital = self.current_capital + total_unrealized
        if potential_capital > self.peak_capital:
            self.peak_capital = potential_capital
    
    def record_trade(self, pnl: float):
        """
        Record a completed trade's P&L
        
        Args:
            pnl: Profit/loss from the trade
        """
        
        self.daily_pnl += pnl
        self.weekly_pnl += pnl
        self.current_capital += pnl
        
        # Update peak capital if new high
        if self.current_capital > self.peak_capital:
            self.peak_capital = self.current_capital
        
        # Track trade history for Kelly calculation
        self.trade_history.add_trade(pnl)
        
        # Check circuit breaker (2+ consecutive losses)
        if self.trade_history.consecutive_losses >= 2:
            self.circuit_breaker_active = True
            logger.warning(f"Circuit breaker activated: {self.trade_history.consecutive_losses} consecutive losses")
        elif self.trade_history.consecutive_losses == 0 and self.circuit_breaker_active:
            self.circuit_breaker_active = False
            logger.info("Circuit breaker deactivated after win")
        
        logger.info(f"Trade recorded: P&L=${pnl:.2f}, "
                   f"Daily=${self.daily_pnl:.2f}, "
                   f"Weekly=${self.weekly_pnl:.2f}, "
                   f"Win Rate={self.trade_history.win_rate:.1%}")
    
    def reset_daily(self):
        """Reset daily counters (call at market open)"""
        
        current_date = datetime.now().date()
        
        # Check if it's a new week (Monday)
        if current_date.weekday() == 0:  # Monday
            self.weekly_pnl = 0.0
            logger.info("Weekly P&L reset")
        
        self.daily_pnl = 0.0
        self.last_reset_date = current_date
        logger.info("Daily counters reset")
    
    def get_drawdown(self) -> float:
        """Get current drawdown percentage"""
        
        if self.peak_capital == 0:
            return 0.0
        
        return (self.peak_capital - self.current_capital) / self.peak_capital
    
    def get_daily_loss(self) -> float:
        """Get daily loss as percentage of capital"""
        
        if self.current_capital == 0:
            return 0.0
        
        return self.daily_pnl / self.current_capital
    
    def get_metrics(self) -> Dict:
        """Get all risk metrics including Kelly stats"""
        
        metrics = {
            'current_capital': self.current_capital,
            'peak_capital': self.peak_capital,
            'daily_pnl': self.daily_pnl,
            'weekly_pnl': self.weekly_pnl,
            'drawdown': self.get_drawdown(),
            'daily_loss_pct': self.get_daily_loss(),
            'max_daily_loss_pct': self.max_daily_loss_pct,
            'max_drawdown_pct': self.max_drawdown_pct,
            'circuit_breaker_active': self.circuit_breaker_active,
            'capital_multiplier': self.current_capital / self.initial_capital
        }
        
        # Add trade history stats
        metrics.update(self.trade_history.get_stats())
        
        # Add Kelly stats if we have enough trades
        if self.trade_history.total_trades >= self.min_trades_for_kelly:
            kelly_result = self.calculate_kelly_position_size()
            metrics['kelly_position_pct'] = kelly_result[0]
            metrics['kelly_raw'] = kelly_result[1]
            metrics['kelly_edge'] = kelly_result[2]
        
        return metrics
    
    def calculate_kelly_position_size(self) -> Tuple[float, float, bool]:
        """
        Calculate Kelly Criterion optimal position size
        
        Kelly formula: f* = (p * b - q) / b
        where:
            p = win rate
            q = 1 - p (loss rate)
            b = win/loss ratio (avg win / avg loss)
        
        We use fractional Kelly (self.kelly_fraction) for safety.
        
        Returns:
            Tuple of (optimal_fraction, raw_kelly, has_positive_edge)
        """
        win_rate = self.trade_history.win_rate
        win_loss_ratio = self.trade_history.win_loss_ratio
        loss_rate = 1.0 - win_rate
        
        # Calculate raw Kelly
        if win_loss_ratio == 0:
            raw_kelly = 0.0
        else:
            raw_kelly = (win_rate * win_loss_ratio - loss_rate) / win_loss_ratio
        
        # Check for positive edge
        has_positive_edge = raw_kelly > 0
        
        # Apply fractional Kelly (e.g., 50% Kelly for conservatism)
        fractional_kelly = raw_kelly * self.kelly_fraction
        
        # Floor at 0 (never negative position)
        optimal_fraction = max(0.0, fractional_kelly)
        
        logger.debug(f"Kelly calculation: WR={win_rate:.1%}, W/L={win_loss_ratio:.2f}, "
                    f"Raw Kelly={raw_kelly:.3f}, Fractional={optimal_fraction:.3f}")
        
        return optimal_fraction, raw_kelly, has_positive_edge
    
    def calculate_compounding_multiplier(self) -> float:
        """
        Calculate continuous compounding multiplier
        
        Position size scales linearly with capital growth:
        multiplier = current_capital / initial_capital
        
        Returns:
            Compounding multiplier (>= 0.1 to prevent tiny sizes)
        """
        if self.initial_capital <= 0:
            return 1.0
        
        multiplier = self.current_capital / self.initial_capital
        
        # Floor at 0.1 to prevent positions becoming too small
        # Cap at 3.0 to prevent over-leveraging after big gains
        return max(0.1, min(3.0, multiplier))
    
    def calculate_position_size(self,
                               capital: float,
                               volatility: float,
                               max_risk_pct: float = 0.02) -> float:
        """
        Calculate position size using Kelly Criterion + volatility + compounding
        
        Formula:
        position_size = min(
            kelly_fraction * kelly_position,
            vol_adjusted_risk,
            max_position_size
        ) * compounding_multiplier * circuit_breaker_adjustment
        
        Args:
            capital: Current capital
            volatility: Current volatility (spread std)
            max_risk_pct: Maximum risk per trade as percentage
            
        Returns:
            Position size as percentage of capital
        """
        
        # Update current capital
        self.current_capital = capital
        
        # Base volatility-adjusted size (existing logic)
        if volatility <= 0:
            vol_adjusted = self.max_position_size_pct
        else:
            vol_adjusted = max_risk_pct / volatility
        
        # Calculate Kelly position size
        if self.trade_history.total_trades >= self.min_trades_for_kelly:
            kelly_fraction, raw_kelly, has_positive_edge = self.calculate_kelly_position_size()
            
            # If negative edge, reduce position size significantly
            if not has_positive_edge:
                kelly_position = vol_adjusted * 0.25  # Reduce to 25% of normal
            else:
                # Kelly-optimal size (capped at max position)
                kelly_position = min(kelly_fraction * 100, self.max_position_size_pct)
        else:
            # Not enough trades for Kelly - use fixed sizing
            kelly_position = vol_adjusted
        
        # Take the minimum of Kelly, volatility-adjusted, and max position
        base_position = min(vol_adjusted, kelly_position, self.max_position_size_pct)
        
        # Apply continuous compounding multiplier
        compounding_multiplier = self.calculate_compounding_multiplier()
        position_size = base_position * compounding_multiplier
        
        # Apply circuit breaker adjustment (reduce by 50% after consecutive losses)
        if self.circuit_breaker_active:
            position_size *= 0.5
            logger.debug(f"Circuit breaker active: position reduced by 50%")
        
        # Final bounds check
        position_size = max(0.001, min(position_size, self.max_position_size_pct))
        
        logger.debug(f"Position sizing: base={base_position:.3f}, "
                    f"compound={compounding_multiplier:.2f}, "
                    f"final={position_size:.3f}")
        
        return position_size
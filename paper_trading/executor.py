"""
Paper Executor Module

Simulates order execution without real money
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import logging
import uuid

logger = logging.getLogger(__name__)


@dataclass
class PaperOrder:
    """Paper order record"""
    
    order_id: str
    timestamp: datetime
    
    # Order details
    action: str  # 'BUY_SPREAD', 'SELL_SPREAD', 'CLOSE_SPREAD', 'STOP_LOSS'
    direction: int  # 1 = long spread, -1 = short spread
    position_size: float  # Percentage of capital
    
    # Execution details
    eurusd_price: float
    gbpusd_price: float
    zscore: float
    
    # Costs
    spread_cost: float = 0.0
    commission: float = 0.0
    slippage: float = 0.0
    
    # Status
    status: str = 'FILLED'  # 'PENDING', 'FILLED', 'CANCELLED'
    
    @property
    def total_cost(self) -> float:
        return self.spread_cost + self.commission + self.slippage


@dataclass
class PaperPosition:
    """Paper position record"""
    
    position_id: str
    opened_at: datetime
    
    # Entry details
    direction: int  # 1 = long spread, -1 = short spread
    position_size: float
    entry_price_eurusd: float
    entry_price_gbpusd: float
    entry_zscore: float
    
    # Current state
    current_price_eurusd: float = 0.0
    current_price_gbpusd: float = 0.0
    current_zscore: float = 0.0
    unrealized_pnl: float = 0.0
    
    # Exit details
    closed_at: Optional[datetime] = None
    exit_price_eurusd: Optional[float] = None
    exit_price_gbpusd: Optional[float] = None
    exit_reason: str = ""
    realized_pnl: float = 0.0
    
    # Costs
    entry_cost: float = 0.0
    exit_cost: float = 0.0
    
    @property
    def is_open(self) -> bool:
        return self.closed_at is None
    
    @property
    def total_cost(self) -> float:
        return self.entry_cost + self.exit_cost
    
    @property
    def net_pnl(self) -> float:
        return self.realized_pnl - self.total_cost if not self.is_open else self.unrealized_pnl


class PaperExecutor:
    """
    Paper trading executor
    
    Simulates order execution with realistic costs but no real money
    """
    
    def __init__(self,
                 initial_capital: float = 10000.0,
                 spread_pips: float = 1.3,        # Realistic spread for GBP/USD-USD/JPY
                 commission_per_lot: float = 0.0, # No commission on FXCM Standard Account
                 slippage_pips: float = 0.3,
                 leverage: int = 100):            # Leverage ratio (100:1 default)
        """
        Initialize paper executor
        
        Args:
            initial_capital: Starting capital
            spread_pips: Bid-ask spread in pips (FXCM Standard: 0.7-1.3, typical 1.0)
            commission_per_lot: Commission per round-turn lot (FXCM Standard: $0, Raw: $3.50)
            slippage_pips: Expected slippage (H1 data: ~0.3 pips)
            leverage: Leverage ratio (100:1 default for aggressive mode)
        """
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.peak_capital = initial_capital
        self.leverage = leverage
        
        # Costs
        self.spread_pips = spread_pips
        self.commission_per_lot = commission_per_lot
        self.slippage_pips = slippage_pips
        
        # Order tracking
        self.orders: List[PaperOrder] = []
        self.positions: List[PaperPosition] = []
        self.closed_positions: List[PaperPosition] = []
        
        logger.info(f"Paper executor initialized with ${initial_capital:.2f}, leverage {leverage}:1")
    
    def execute_order(self, 
                     signal: Dict,
                     current_data: Dict) -> Optional[PaperOrder]:
        """
        Execute a paper order
        
        Args:
            signal: Signal dictionary from strategy
            current_data: Current market data
            
        Returns:
            PaperOrder if executed, None otherwise
        """
        
        action = signal.get('action', 'HOLD')
        
        if action == 'HOLD':
            return None
        
        # Get prices (using eurusd field for USD/JPY single-pair trading)
        usdjpy_price = current_data['eurusd']['close']
        timestamp = current_data['timestamp']
        zscore = signal.get('zscore', 0)
        
        # Calculate costs with leverage
        # position_size is a fraction (e.g., 1.0 = 100% of capital)
        # With leverage, actual position = capital * leverage
        leverage_fraction = signal.get('position_size', 1.0) * self.leverage
        position_value = self.current_capital * leverage_fraction
        
        spread_cost = (self.spread_pips / 10000) * position_value
        commission = (self.commission_per_lot / 100000) * position_value
        slippage = (self.slippage_pips / 10000) * position_value
        
        # Create order
        order = PaperOrder(
            order_id=str(uuid.uuid4())[:8],
            timestamp=timestamp,
            action=action,
            direction=signal.get('direction', 0),
            position_size=leverage_fraction,
            eurusd_price=usdjpy_price,
            gbpusd_price=0.0,  # Not used for single-pair trading
            zscore=zscore,
            spread_cost=spread_cost,
            commission=commission,
            slippage=slippage
        )
        
        self.orders.append(order)
        
        # Execute based on action
        if action in ['BUY_SPREAD', 'SELL_SPREAD']:
            self._open_position(order, current_data)
        elif action in ['CLOSE_SPREAD', 'STOP_LOSS']:
            self._close_position(order, current_data)
        
        return order
    
    def _open_position(self, order: PaperOrder, current_data: Dict):
        """Open a new position"""
        
        position = PaperPosition(
            position_id=order.order_id,
            opened_at=order.timestamp,
            direction=order.direction,
            position_size=order.position_size,
            entry_price_eurusd=order.eurusd_price,
            entry_price_gbpusd=order.gbpusd_price,
            entry_zscore=order.zscore,
            current_price_eurusd=order.eurusd_price,
            current_price_gbpusd=order.gbpusd_price,
            current_zscore=order.zscore,
            entry_cost=order.total_cost
        )
        
        self.positions.append(position)
        
        # Deduct entry costs from capital
        self.current_capital -= order.total_cost
        
        logger.info(f"Opened {order.action}: {order.order_id} "
                   f"@ Z={order.zscore:.2f}, Cost=${order.total_cost:.2f}")
    
    def _close_position(self, order: PaperOrder, current_data: Dict):
        """Close an existing position"""
        
        if not self.positions:
            logger.warning("No positions to close")
            return
        
        # Find matching position
        # For simplicity, close the most recent position with matching direction
        matching_positions = [p for p in self.positions 
                            if p.direction == order.direction and p.is_open]
        
        if not matching_positions:
            logger.warning(f"No matching positions found for direction {order.direction}")
            return
        
        position = matching_positions[-1]  # Close most recent
        
        # Update position
        position.closed_at = order.timestamp
        position.exit_price_eurusd = order.eurusd_price
        position.exit_price_gbpusd = order.gbpusd_price
        position.current_zscore = order.zscore
        position.exit_cost = order.total_cost
        position.exit_reason = order.action
        
        # Calculate P&L for single-pair trading (USD/JPY only)
        price_return = (position.exit_price_eurusd - position.entry_price_eurusd) / position.entry_price_eurusd
        
        if position.direction == 1:
            # Long position
            position.realized_pnl = price_return * position.position_size * self.current_capital
        else:
            # Short position
            position.realized_pnl = -price_return * position.position_size * self.current_capital
        
        # Update capital
        self.current_capital += position.realized_pnl
        
        # Update peak capital
        if self.current_capital > self.peak_capital:
            self.peak_capital = self.current_capital
        
        # Move to closed positions
        self.positions.remove(position)
        self.closed_positions.append(position)
        
        logger.info(f"Closed {order.action}: {position.position_id} "
                   f"P&L=${position.realized_pnl:.2f} (${position.net_pnl:.2f} net)")
    
    def update_positions(self, current_data: Dict):
        """Update unrealized P&L for open positions"""
        
        usdjpy_price = current_data['eurusd']['close']
        
        for position in self.positions:
            position.current_price_eurusd = usdjpy_price
            
            # Calculate unrealized P&L for single-pair trading
            price_return = (usdjpy_price - position.entry_price_eurusd) / position.entry_price_eurusd
            
            if position.direction == 1:
                # Long position
                position.unrealized_pnl = price_return * position.position_size * self.current_capital
            else:
                # Short position
                position.unrealized_pnl = -price_return * position.position_size * self.current_capital
    
    def get_equity(self) -> float:
        """Get current equity (capital + unrealized P&L)"""
        
        unrealized = sum(p.unrealized_pnl for p in self.positions)
        return self.current_capital + unrealized
    
    def get_performance(self) -> Dict:
        """Get current performance metrics"""
        
        total_trades = len(self.closed_positions)
        winning_trades = sum(1 for p in self.closed_positions if p.realized_pnl > 0)
        losing_trades = total_trades - winning_trades
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        gross_profit = sum(p.realized_pnl for p in self.closed_positions if p.realized_pnl > 0)
        gross_loss = abs(sum(p.realized_pnl for p in self.closed_positions if p.realized_pnl < 0))
        net_profit = gross_profit - gross_loss
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        equity = self.get_equity()
        total_return = (equity - self.initial_capital) / self.initial_capital * 100
        drawdown = (self.peak_capital - equity) / self.peak_capital * 100 if self.peak_capital > 0 else 0
        
        return {
            'current_capital': self.current_capital,
            'equity': equity,
            'peak_capital': self.peak_capital,
            'total_return_pct': total_return,
            'drawdown_pct': drawdown,
            'total_trades': total_trades,
            'open_positions': len(self.positions),
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate * 100,
            'gross_profit': gross_profit,
            'gross_loss': gross_loss,
            'net_profit': net_profit,
            'profit_factor': profit_factor
        }
    
    def get_position_summary(self) -> List[Dict]:
        """Get summary of open positions"""
        
        return [{
            'id': p.position_id,
            'direction': 'LONG' if p.direction > 0 else 'SHORT',
            'opened_at': p.opened_at,
            'size': f"{p.position_size*100:.1f}%",
            'entry_z': f"{p.entry_zscore:.2f}",
            'unrealized_pnl': f"${p.unrealized_pnl:.2f}"
        } for p in self.positions]
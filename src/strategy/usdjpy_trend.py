"""
USD/JPY Trend Following Strategy

High-frequency trend following strategy with asymmetric risk/reward.
Targets 20 pips with 5 pip stop loss.
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class USDJPYTrendStrategy:
    """
    USD/JPY Trend Following Strategy
    
    Uses moving average crossover to identify trends.
    Enters on crossover and exits at fixed targets/stops.
    """
    
    def __init__(self,
                 fast_ma: int = 5,
                 slow_ma: int = 20,
                 target_pips: float = 20.0,
                 stop_pips: float = 5.0,
                 spread_pips: float = 1.2):
        """
        Initialize strategy
        
        Args:
            fast_ma: Fast moving average period
            slow_ma: Slow moving average period
            target_pips: Take profit in pips
            stop_pips: Stop loss in pips
            spread_pips: Expected spread cost
        """
        self.fast_ma = fast_ma
        self.slow_ma = slow_ma
        self.target_pips = target_pips
        self.stop_pips = stop_pips
        self.spread_pips = spread_pips
        
        # State
        self.position = 0  # 0=none, 1=long, -1=short
        self.entry_price = 0.0
        self.entry_bar = 0
        self.current_bar = 0
        
        logger.info(f"Strategy initialized: target={target_pips} pips, stop={stop_pips} pips [JPY pairs: pips = price_diff * 100]")
    
    def calculate_signals(self, market_data: Dict) -> Dict:
        """
        Calculate trading signals from market data
        
        Args:
            market_data: Dictionary with USDJPY data
            
        Returns:
            Dictionary with signal information
        """
        
        # Get USDJPY data
        if 'USDJPY' not in market_data:
            return {'action': 'HOLD', 'reason': 'Missing USDJPY data'}
        
        df = market_data['USDJPY']
        
        if len(df) < self.slow_ma + 1:
            return {'action': 'HOLD', 'reason': 'Insufficient data'}
        
        # Calculate moving averages
        close = df['close']
        fast_ma = close.rolling(self.fast_ma).mean()
        slow_ma = close.rolling(self.slow_ma).mean()
        
        # Get current and previous values
        current_fast = fast_ma.iloc[-1]
        current_slow = slow_ma.iloc[-1]
        prev_fast = fast_ma.iloc[-2]
        prev_slow = slow_ma.iloc[-2]
        current_price = close.iloc[-1]
        
        if pd.isna(current_fast) or pd.isna(current_slow):
            return {'action': 'HOLD', 'reason': 'NaN in MAs'}
        
        self.current_bar += 1
        
        # Check for exit
        if self.position != 0:
            pips = self._calculate_pips(current_price)
            
            # Get intrabar prices for proper stop loss checking
            low_price = df['low'].iloc[-1]
            high_price = df['high'].iloc[-1]
            
            # Exit conditions
            if self.position == 1:  # Long
                # For longs, check LOW price for stop (worst case)
                low_pips = self._calculate_pips(low_price)
                
                if pips >= self.target_pips:
                    self.position = 0
                    return {
                        'action': 'EXIT',
                        'reason': f'Target hit: +{pips:.1f} pips',
                        'exit_type': 'target'
                    }
                elif low_pips <= -self.stop_pips:
                    # Stop hit by intrabar low
                    self.position = 0
                    return {
                        'action': 'EXIT',
                        'reason': f'Stop hit: {low_pips:.1f} pips (low={low_price:.3f})',
                        'exit_type': 'stop'
                    }
            elif self.position == -1:  # Short
                # For shorts, check HIGH price for stop (worst case)
                high_pips = self._calculate_pips(high_price)
                
                if pips >= self.target_pips:
                    self.position = 0
                    return {
                        'action': 'EXIT',
                        'reason': f'Target hit: +{pips:.1f} pips',
                        'exit_type': 'target'
                    }
                elif high_pips <= -self.stop_pips:
                    # Stop hit by intrabar high
                    self.position = 0
                    return {
                        'action': 'EXIT',
                        'reason': f'Stop hit: {high_pips:.1f} pips (high={high_price:.3f})',
                        'exit_type': 'stop'
                    }
        
        # Check for entry
        if self.position == 0:
            # Long: Fast crosses above Slow
            if current_fast > current_slow and prev_fast <= prev_slow:
                self.position = 1
                self.entry_price = current_price
                self.entry_bar = self.current_bar
                return {
                    'action': 'BUY',
                    'reason': f'Fast MA ({current_fast:.5f}) > Slow MA ({current_slow:.5f})',
                    'entry_price': current_price
                }
            
            # Short: Fast crosses below Slow
            elif current_fast < current_slow and prev_fast >= prev_slow:
                self.position = -1
                self.entry_price = current_price
                self.entry_bar = self.current_bar
                return {
                    'action': 'SELL',
                    'reason': f'Fast MA ({current_fast:.5f}) < Slow MA ({current_slow:.5f})',
                    'entry_price': current_price
                }
        
        return {'action': 'HOLD', 'reason': 'No signal'}
    
    def _calculate_pips(self, current_price: float) -> float:
        """
        Calculate current P&L in pips for USD/JPY
        
        USD/JPY is a JPY pair where 1 pip = 0.01 (2 decimal places)
        Formula: pips = (price_diff) * 100
        
        For comparison:
        - EUR/USD: 1 pip = 0.0001, so pips = price_diff * 10000
        - USD/JPY: 1 pip = 0.01, so pips = price_diff * 100
        """
        if self.position == 0:
            return 0.0
        
        if self.position == 1:  # Long
            raw_pips = (current_price - self.entry_price) * 100
        else:  # Short
            raw_pips = -(current_price - self.entry_price) * 100
        
        return raw_pips - self.spread_pips
    
    def reset(self):
        """Reset strategy state"""
        self.position = 0
        self.entry_price = 0.0
        self.entry_bar = 0
        self.current_bar = 0

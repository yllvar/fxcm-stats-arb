"""
Statistical Arbitrage Strategy Module

Implements the optimized pairs trading strategy for EUR/USD vs GBP/USD
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class StatisticalArbitrageStrategy:
    """
    Statistical Arbitrage Strategy for EUR/USD vs GBP/USD
    
    This strategy exploits temporary price deviations between highly correlated pairs.
    When the spread between EUR/USD and GBP/USD deviates significantly from its mean,
    we go long one pair and short the other, expecting mean reversion.
    """
    
    def __init__(self,
                 lookback_period: int = 20,
                 entry_threshold: float = 3.0,
                 exit_threshold: float = 1.0,
                 stop_loss_threshold: float = 4.0,
                 min_correlation: float = 0.50,
                 entry_confirmation_bars: int = 0,
                 min_holding_bars: int = 0,
                 use_trailing_stop: bool = False):
        """
        Initialize strategy parameters
        
        Args:
            lookback_period: Period for calculating spread statistics
            entry_threshold: Z-score threshold to enter trade
            exit_threshold: Z-score threshold to exit trade
            stop_loss_threshold: Z-score threshold to stop out
            min_correlation: Minimum correlation to trade
            entry_confirmation_bars: Bars Z must be extreme before entry (reduces false signals)
            min_holding_bars: Minimum bars to hold position (prevents quick exits)
            use_trailing_stop: Use trailing stop instead of fixed stop loss
        """
        self.lookback_period = lookback_period
        self.entry_threshold = entry_threshold
        self.exit_threshold = exit_threshold
        self.stop_loss_threshold = stop_loss_threshold
        self.min_correlation = min_correlation
        
        # NEW: Entry confirmation and timing filters
        self.entry_confirmation_bars = entry_confirmation_bars
        self.min_holding_bars = min_holding_bars
        self.use_trailing_stop = use_trailing_stop
        
        # Current state
        self.position = 0  # 0 = no position, 1 = long spread, -1 = short spread
        self.entry_zscore = 0.0
        self.entry_bar = 0  # Bar when position was entered
        self.current_bar = 0  # Current bar counter
        self.extreme_bars = 0  # Consecutive bars with extreme Z
        self.last_zscore = 0.0
        self.trailing_stop_z = 0.0  # Trailing stop level
        
        logger.info(f"Strategy initialized: entry={entry_threshold}, exit={exit_threshold}, "
                   f"stop={stop_loss_threshold}, lookback={lookback_period}, "
                   f"min_corr={min_correlation}")
    
    def calculate_signals(self, market_data: Dict) -> Dict:
        """
        Calculate trading signals from market data
        
        Args:
            market_data: Dictionary with pair data
            
        Returns:
            Dictionary with signal information
        """
        
        # Get data for both pairs
        if 'EUR/USD' not in market_data or 'GBP/USD' not in market_data:
            logger.warning("Missing required pairs in market data")
            return {'action': 'HOLD', 'reason': 'Missing data'}
        
        eurusd_data = market_data['EUR/USD']
        gbpusd_data = market_data['GBP/USD']
        
        # Calculate returns
        eurusd_returns = eurusd_data['close'].pct_change()
        gbpusd_returns = gbpusd_data['close'].pct_change()
        
        # Align data
        aligned_data = pd.DataFrame({
            'eurusd_return': eurusd_returns,
            'gbpusd_return': gbpusd_returns
        }).dropna()
        
        if len(aligned_data) < self.lookback_period:
            return {'action': 'HOLD', 'reason': 'Insufficient data'}
        
        # Calculate spread
        spread = aligned_data['eurusd_return'] - aligned_data['gbpusd_return']
        
        # Calculate rolling correlation
        correlation = aligned_data['eurusd_return'].rolling(
            self.lookback_period
        ).corr(aligned_data['gbpusd_return']).iloc[-1]
        
        # Calculate z-score of spread
        spread_mean = spread.rolling(self.lookback_period).mean().iloc[-1]
        spread_std = spread.rolling(self.lookback_period).std().iloc[-1]
        
        if spread_std == 0 or np.isnan(spread_std):
            return {'action': 'HOLD', 'reason': 'Zero spread volatility'}
        
        current_spread = spread.iloc[-1]
        zscore = (current_spread - spread_mean) / spread_std
        
        # Update bar counter
        self.current_bar += 1
        
        # Track consecutive extreme Z-bars for entry confirmation
        self._update_extreme_bars(zscore)
        
        # Check correlation threshold
        if np.isnan(correlation) or correlation < self.min_correlation:
            logger.info(f"Correlation {correlation:.4f} below threshold {self.min_correlation}")
            return {'action': 'HOLD', 'reason': 'Low correlation'}
        
        # Generate signal based on current position
        signal = self._generate_signal(zscore, correlation)
        
        # Store last zscore
        self.last_zscore = zscore
        
        return signal
    
    def _update_extreme_bars(self, zscore: float):
        """Track consecutive bars with extreme Z-score for entry confirmation"""
        
        if abs(zscore) > self.entry_threshold:
            self.extreme_bars += 1
        else:
            self.extreme_bars = 0
    
    def _check_min_holding_period(self) -> bool:
        """Check if minimum holding period has elapsed"""
        if self.position == 0:
            return True
        bars_held = self.current_bar - self.entry_bar
        return bars_held >= self.min_holding_bars
    
    def _update_trailing_stop(self, zscore: float):
        """Update trailing stop based on price movement in our favor"""
        if not self.use_trailing_stop or self.position == 0:
            return
        
        if self.position == 1:  # Long spread (Z rising is good)
            # Move trailing stop up as Z rises
            new_stop = zscore - self.stop_loss_threshold * 0.5
            self.trailing_stop_z = max(self.trailing_stop_z, new_stop)
        elif self.position == -1:  # Short spread (Z falling is good)
            # Move trailing stop down as Z falls
            new_stop = zscore + self.stop_loss_threshold * 0.5
            self.trailing_stop_z = min(self.trailing_stop_z, new_stop)
    
    def _generate_signal(self, zscore: float, correlation: float) -> Dict:
        """
        Generate trading signal based on z-score with entry confirmation
        and minimum holding period
        
        Args:
            zscore: Current z-score of spread
            correlation: Current correlation between pairs
            
        Returns:
            Signal dictionary
        """
        
        if self.position == 0:
            # No current position - check for entry with confirmation
            if zscore < -self.entry_threshold and self.extreme_bars >= self.entry_confirmation_bars:
                # Spread is low - buy eurusd, sell gbpusd (long spread)
                # ENTRY CONFIRMED: Z was extreme for N bars
                self.position = 1
                self.entry_zscore = zscore
                self.entry_bar = self.current_bar
                self.trailing_stop_z = zscore - self.stop_loss_threshold
                return {
                    'action': 'BUY_SPREAD',
                    'zscore': zscore,
                    'correlation': correlation,
                    'reason': f'Z={zscore:.2f} extreme for {self.extreme_bars} bars, entering long'
                }
            elif zscore > self.entry_threshold and self.extreme_bars >= self.entry_confirmation_bars:
                # Spread is high - sell eurusd, buy gbpusd (short spread)
                # ENTRY CONFIRMED: Z was extreme for N bars
                self.position = -1
                self.entry_zscore = zscore
                self.entry_bar = self.current_bar
                self.trailing_stop_z = zscore + self.stop_loss_threshold
                return {
                    'action': 'SELL_SPREAD',
                    'zscore': zscore,
                    'correlation': correlation,
                    'reason': f'Z={zscore:.2f} extreme for {self.extreme_bars} bars, entering short'
                }
            elif abs(zscore) > self.entry_threshold and self.extreme_bars < self.entry_confirmation_bars:
                # Z is extreme but not confirmed yet
                return {
                    'action': 'HOLD',
                    'zscore': zscore,
                    'correlation': correlation,
                    'reason': f'Z={zscore:.2f} extreme, waiting for confirmation ({self.extreme_bars}/{self.entry_confirmation_bars})'
                }
            else:
                return {
                    'action': 'HOLD',
                    'zscore': zscore,
                    'correlation': correlation,
                    'reason': f'Z={zscore:.2f} within thresholds'
                }
        
        elif self.position == 1:
            # Long spread - check for exit
            # Update trailing stop
            self._update_trailing_stop(zscore)
            
            # Check minimum holding period first
            if not self._check_min_holding_period():
                return {
                    'action': 'HOLD',
                    'position': 'LONG_SPREAD',
                    'zscore': zscore,
                    'reason': f'Holding (min period not met)'
                }
            
            # Exit when Z reverts towards zero (mean reversion)
            # Original logic: exit when zscore > -exit_threshold
            if zscore > -self.exit_threshold:
                # Exit long spread - spread has reverted towards mean
                self.position = 0
                return {
                    'action': 'CLOSE_SPREAD',
                    'zscore': zscore,
                    'entry_zscore': self.entry_zscore,
                    'reason': f'Z={zscore:.2f} reverted towards mean, taking profit'
                }
            # Check trailing stop
            elif self.use_trailing_stop and zscore < self.trailing_stop_z:
                self.position = 0
                return {
                    'action': 'STOP_LOSS',
                    'zscore': zscore,
                    'entry_zscore': self.entry_zscore,
                    'reason': f'Trailing stop hit at Z={zscore:.2f}'
                }
            # Fixed stop loss
            elif zscore < -self.stop_loss_threshold:
                self.position = 0
                return {
                    'action': 'STOP_LOSS',
                    'zscore': zscore,
                    'entry_zscore': self.entry_zscore,
                    'reason': f'Stop loss: Z={zscore:.2f}'
                }
            else:
                return {
                    'action': 'HOLD',
                    'position': 'LONG_SPREAD',
                    'zscore': zscore,
                    'reason': 'Holding long spread'
                }
        
        elif self.position == -1:
            # Short spread - check for exit
            # Update trailing stop
            self._update_trailing_stop(zscore)
            
            # Check minimum holding period first
            if not self._check_min_holding_period():
                return {
                    'action': 'HOLD',
                    'position': 'SHORT_SPREAD',
                    'zscore': zscore,
                    'reason': f'Holding (min period not met)'
                }
            
            # Exit when Z reverts towards zero (mean reversion)
            # Original logic: exit when zscore < exit_threshold
            if zscore < self.exit_threshold:
                # Exit short spread - spread has reverted towards mean
                self.position = 0
                return {
                    'action': 'CLOSE_SPREAD',
                    'zscore': zscore,
                    'entry_zscore': self.entry_zscore,
                    'reason': f'Z={zscore:.2f} reverted towards mean, taking profit'
                }
            # Check trailing stop
            elif self.use_trailing_stop and zscore > self.trailing_stop_z:
                self.position = 0
                return {
                    'action': 'STOP_LOSS',
                    'zscore': zscore,
                    'entry_zscore': self.entry_zscore,
                    'reason': f'Trailing stop hit at Z={zscore:.2f}'
                }
            # Fixed stop loss
            elif zscore > self.stop_loss_threshold:
                self.position = 0
                return {
                    'action': 'STOP_LOSS',
                    'zscore': zscore,
                    'entry_zscore': self.entry_zscore,
                    'reason': f'Stop loss: Z={zscore:.2f}'
                }
            else:
                return {
                    'action': 'HOLD',
                    'position': 'SHORT_SPREAD',
                    'zscore': zscore,
                    'reason': 'Holding short spread'
                }
        
        return {'action': 'HOLD', 'reason': 'Unknown state'}
    
    def get_position(self) -> int:
        """Get current position"""
        return self.position
    
    def reset_position(self):
        """Reset position (for testing)"""
        self.position = 0
        self.entry_zscore = 0.0
        self.entry_bar = 0
        self.extreme_bars = 0
        self.trailing_stop_z = 0.0
    
    def reset_counters(self):
        """Reset all counters (for new session)"""
        self.current_bar = 0
        self.extreme_bars = 0
        self.last_zscore = 0.0
        self.reset_position()
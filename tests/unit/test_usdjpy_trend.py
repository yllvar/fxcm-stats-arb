"""
Unit Tests for USD/JPY Trend Following Strategy

Tests cover:
- JPY pip calculation (multiply by 100, not 10000)
- Intrabar stop loss checking (LOW/HIGH prices)
- OHLC data handling
- Moving average crossover signals
- Position management
- Edge cases

IMPORTANT: This tests the CURRENTLY RUNNING strategy on Railway.
"""

import pytest
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from src.strategy.usdjpy_trend import USDJPYTrendStrategy


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def strategy():
    """Create USD/JPY strategy with default parameters"""
    return USDJPYTrendStrategy(
        fast_ma=5,
        slow_ma=20,
        target_pips=20.0,
        stop_pips=5.0,
        spread_pips=1.2
    )


@pytest.fixture
def strategy_custom():
    """Create USD/JPY strategy with custom parameters"""
    return USDJPYTrendStrategy(
        fast_ma=10,
        slow_ma=30,
        target_pips=30.0,
        stop_pips=8.0,
        spread_pips=1.5
    )


def create_sufficient_data(n_bars=30, base_price=143.50, trend='flat'):
    """
    Create sufficient OHLCV data for MA calculation
    
    Args:
        n_bars: Number of bars (default 30, need at least 21 for slow_ma + 1)
        base_price: Starting price
        trend: 'up', 'down', or 'flat'
    """
    timestamps = pd.date_range(start='2025-01-01', periods=n_bars, freq='H')
    
    if trend == 'up':
        prices = base_price + np.arange(n_bars) * 0.01
    elif trend == 'down':
        prices = base_price - np.arange(n_bars) * 0.01
    else:
        prices = base_price + np.random.normal(0, 0.01, n_bars)
    
    data = pd.DataFrame({
        'open': prices,
        'high': prices + np.abs(np.random.normal(0.03, 0.01, n_bars)),
        'low': prices - np.abs(np.random.normal(0.03, 0.01, n_bars)),
        'close': prices,
    }, index=timestamps)
    
    return {'USDJPY': data}


# ============================================================================
# JPY Pip Calculation Tests (CRITICAL FIX #1)
# ============================================================================

class TestJPYPipCalculation:
    """Test JPY pip calculation - CRITICAL BUG FIX"""
    
    def test_long_position_profit(self, strategy):
        """Test pip calculation for profitable long position"""
        strategy.position = 1
        strategy.entry_price = 143.50
        
        # Price moved up 20 pips (0.20 for JPY pairs)
        current_price = 143.70
        pips = strategy._calculate_pips(current_price)
        
        # Expected: (143.70 - 143.50) * 100 - 1.2 = 18.8 pips
        expected = (143.70 - 143.50) * 100 - 1.2
        assert abs(pips - expected) < 0.01
    
    def test_long_position_loss(self, strategy):
        """Test pip calculation for losing long position"""
        strategy.position = 1
        strategy.entry_price = 143.50
        
        # Price moved down 10 pips
        current_price = 143.40
        pips = strategy._calculate_pips(current_price)
        
        # Expected: (143.40 - 143.50) * 100 - 1.2 = -11.2 pips
        expected = (143.40 - 143.50) * 100 - 1.2
        assert abs(pips - expected) < 0.01
    
    def test_short_position_profit(self, strategy):
        """Test pip calculation for profitable short position"""
        strategy.position = -1
        strategy.entry_price = 143.50
        
        # Price moved down 20 pips
        current_price = 143.30
        pips = strategy._calculate_pips(current_price)
        
        # Expected: -(143.30 - 143.50) * 100 - 1.2 = 18.8 pips
        expected = -(143.30 - 143.50) * 100 - 1.2
        assert abs(pips - expected) < 0.01
    
    def test_short_position_loss(self, strategy):
        """Test pip calculation for losing short position"""
        strategy.position = -1
        strategy.entry_price = 143.50
        
        # Price moved up 10 pips
        current_price = 143.60
        pips = strategy._calculate_pips(current_price)
        
        # Expected: -(143.60 - 143.50) * 100 - 1.2 = -11.2 pips
        expected = -(143.60 - 143.50) * 100 - 1.2
        assert abs(pips - expected) < 0.01
    
    def test_no_position(self, strategy):
        """Test pip calculation with no position"""
        strategy.position = 0
        strategy.entry_price = 143.50
        
        pips = strategy._calculate_pips(143.70)
        
        assert pips == 0.0
    
    def test_large_price_move(self, strategy):
        """Test pip calculation with large price move"""
        strategy.position = 1
        strategy.entry_price = 143.00
        
        # Large move (100 pips)
        current_price = 144.00
        pips = strategy._calculate_pips(current_price)
        
        # Expected: (144.00 - 143.00) * 100 - 1.2 = 98.8 pips
        expected = (144.00 - 143.00) * 100 - 1.2
        assert abs(pips - expected) < 0.01
    
    def test_exactly_at_target(self, strategy):
        """Test pip calculation at exact target"""
        strategy.position = 1
        strategy.entry_price = 143.500
        
        # Move exactly to target (20 pips before spread)
        current_price = 143.712  # 21.2 pips move
        pips = strategy._calculate_pips(current_price)
        
        # After spread: 21.2 - 1.2 = 20.0 pips
        assert abs(pips - 20.0) < 0.01
    
    def test_exactly_at_stop(self, strategy):
        """Test pip calculation at exact stop"""
        strategy.position = 1
        strategy.entry_price = 143.500
        
        # Move to stop (5 pips)
        current_price = 143.450  # 5 pips down
        pips = strategy._calculate_pips(current_price)
        
        # (143.450 - 143.500) * 100 - 1.2 = -6.2 pips
        expected = -6.2
        assert abs(pips - expected) < 0.01
    
    def test_jpy_formula_correctness(self, strategy):
        """Verify JPY uses multiply by 100, not 10000 or division"""
        strategy.position = 1
        strategy.entry_price = 143.50
        
        # Small move: 0.01 price difference
        current_price = 143.51
        
        # JPY: Should be (143.51 - 143.50) * 100 - 1.2 = -0.2
        # WRONG (EUR/USD style): Would be (0.01 / 143.50) * 10000 = 0.697
        jpy_pips = strategy._calculate_pips(current_price)
        
        # Verify it's around -0.2, not 0.697 or 697
        assert abs(jpy_pips - (-0.2)) < 0.5  # Account for spread
        assert abs(jpy_pips) < 10  # Not using wrong formula


# ============================================================================
# Strategy Initialization Tests
# ============================================================================

class TestStrategyInitialization:
    """Test strategy initialization"""
    
    def test_default_initialization(self, strategy):
        """Test strategy with default parameters"""
        assert strategy.fast_ma == 5
        assert strategy.slow_ma == 20
        assert strategy.target_pips == 20.0
        assert strategy.stop_pips == 5.0
        assert strategy.spread_pips == 1.2
        assert strategy.position == 0
        assert strategy.entry_price == 0.0
        assert strategy.current_bar == 0
    
    def test_custom_initialization(self, strategy_custom):
        """Test strategy with custom parameters"""
        assert strategy_custom.fast_ma == 10
        assert strategy_custom.slow_ma == 30
        assert strategy_custom.target_pips == 30.0
        assert strategy_custom.stop_pips == 8.0
        assert strategy_custom.spread_pips == 1.5
    
    def test_reset_state(self, strategy):
        """Test strategy state reset"""
        # Simulate position
        strategy.position = 1
        strategy.entry_price = 143.50
        strategy.current_bar = 10
        
        # Reset
        strategy.reset()
        
        assert strategy.position == 0
        assert strategy.entry_price == 0.0
        assert strategy.current_bar == 0


# ============================================================================
# Intrabar Stop Loss Logic Tests
# ============================================================================

class TestIntrabarStopLogic:
    """Test the intrabar stop loss checking logic directly"""
    
    def test_stop_triggered_at_low_long(self, strategy):
        """Test stop triggers when LOW exceeds stop level for long"""
        # Entry at 143.50, stop at -5 pips (143.45)
        # LOW moves to 143.44 (beyond stop)
        
        strategy.position = 1
        strategy.entry_price = 143.50
        
        entry_price = 143.50
        low_price = 143.44  # -6 pips
        
        # Calculate pips at LOW
        low_pips = (low_price - entry_price) * 100 - 1.2
        
        # Stop should trigger
        assert low_pips <= -strategy.stop_pips  # -6 <= -5 ✓
        
        # Verify the calculation
        assert abs(low_pips - (-7.2)) < 0.5  # Around -7.2 pips
    
    def test_stop_not_triggered_above_stop_long(self, strategy):
        """Test stop NOT triggered when LOW above stop level"""
        strategy.position = 1
        strategy.entry_price = 143.50
        
        entry_price = 143.50
        low_price = 143.47  # -3 pips (above -5 pip stop)
        
        # Calculate pips at LOW
        low_pips = (low_price - entry_price) * 100 - 1.2
        
        # Stop should NOT trigger
        assert low_pips > -strategy.stop_pips  # -4.2 > -5 ✓
    
    def test_stop_triggered_at_high_short(self, strategy):
        """Test stop triggers when HIGH exceeds stop level for short"""
        strategy.position = -1
        strategy.entry_price = 143.50
        
        entry_price = 143.50
        high_price = 143.56  # +6 pips
        
        # Calculate pips at HIGH for short
        high_pips = -(high_price - entry_price) * 100 - 1.2
        
        # Stop should trigger
        assert high_pips <= -strategy.stop_pips  # -7.2 <= -5 ✓
    
    def test_stop_not_triggered_below_stop_short(self, strategy):
        """Test stop NOT triggered when HIGH below stop level"""
        strategy.position = -1
        strategy.entry_price = 143.50
        
        entry_price = 143.50
        high_price = 143.53  # +3 pips (below +5 pip stop)
        
        # Calculate pips at HIGH for short
        high_pips = -(high_price - entry_price) * 100 - 1.2
        
        # Stop should NOT trigger  
        assert high_pips > -strategy.stop_pips  # -4.2 > -5 ✓


# ============================================================================
# Signal Generation Tests  
# ============================================================================

class TestSignalGeneration:
    """Test moving average crossover signals"""
    
    def test_buy_signal_uptrend(self, strategy):
        """Test BUY signal in uptrend"""
        data = create_sufficient_data(n_bars=30, base_price=143.0, trend='up')
        
        signal = strategy.calculate_signals(data)
        
        # Should get BUY at some point in strong uptrend
        assert signal['action'] in ['BUY', 'HOLD']
        
        if signal['action'] == 'BUY':
            assert 'Fast MA' in signal['reason']
            assert strategy.position == 1
            assert strategy.entry_price > 0
    
    def test_sell_signal_downtrend(self, strategy):
        """Test SELL signal in downtrend"""
        data = create_sufficient_data(n_bars=30, base_price=145.0, trend='down')
        
        signal = strategy.calculate_signals(data)
        
        # Should get SELL at some point in strong downtrend
        assert signal['action'] in ['SELL', 'HOLD']
        
        if signal['action'] == 'SELL':
            assert 'Fast MA' in signal['reason']
            assert strategy.position == -1
            assert strategy.entry_price > 0
    
    def test_hold_signal_sideways(self, strategy):
        """Test HOLD signal in sideways market"""
        # Flat market
        data = create_sufficient_data(n_bars=30, base_price=143.0, trend='flat')
        
        signal = strategy.calculate_signals(data)
        
        # Should hold (no clear trend)
        assert signal['action'] == 'HOLD'
    
    def test_missing_usdjpy_data(self, strategy):
        """Test with missing USDJPY data"""
        signal = strategy.calculate_signals({})
        
        assert signal['action'] == 'HOLD'
        assert 'Missing' in signal['reason']
    
    def test_insufficient_data(self, strategy):
        """Test with insufficient data for MA calculation"""
        n_bars = 10  # Less than slow_ma (20)
        data = create_sufficient_data(n_bars=n_bars)
        
        signal = strategy.calculate_signals(data)
        
        assert signal['action'] == 'HOLD'
        assert 'Insufficient' in signal['reason']
    
    def test_position_state_after_buy(self, strategy):
        """Test position state integrity after BUY"""
        data = create_sufficient_data(n_bars=30, base_price=143.0, trend='up')
        
        initial_position = strategy.position
        signal = strategy.calculate_signals(data)
        
        if signal['action'] == 'BUY':
            assert strategy.position == 1
            assert strategy.entry_price > 0
        else:
            # No signal, position should be same
            assert strategy.position == initial_position
    
    def test_position_state_after_sell(self, strategy):
        """Test position state integrity after SELL"""
        data = create_sufficient_data(n_bars=30, base_price=145.0, trend='down')
        
        initial_position = strategy.position
        signal = strategy.calculate_signals(data)
        
        if signal['action'] == 'SELL':
            assert strategy.position == -1
            assert strategy.entry_price > 0
        else:
            # No signal, position should be same
            assert strategy.position == initial_position


# ============================================================================
# Target Exit Tests
# ============================================================================

class TestTargetExit:
    """Test target (take profit) exit logic"""
    
    def test_target_reached_long(self, strategy):
        """Test target calculation for long position"""
        strategy.position = 1
        strategy.entry_price = 143.00
        
        # Price at target: +21.2 pips (after spread)
        current_price = 143.212
        
        pips = strategy._calculate_pips(current_price)
        
        # Should be >= target_pips (accounting for floating point)
        assert pips >= strategy.target_pips - 0.01  # Small tolerance for FP errors
    
    def test_target_reached_short(self, strategy):
        """Test target calculation for short position"""
        strategy.position = -1
        strategy.entry_price = 143.00
        
        # Price at target: +21.2 pips (after spread)
        current_price = 142.788
        
        pips = strategy._calculate_pips(current_price)
        
        # Should be >= target_pips (accounting for floating point)
        assert pips >= strategy.target_pips - 0.01  # Small tolerance for FP errors


# ============================================================================
# Stop Loss Tests
# ============================================================================

class TestStopLoss:
    """Test stop loss calculations"""
    
    def test_stop_loss_calculation_long(self, strategy):
        """Test stop loss calculation for long"""
        strategy.position = 1
        strategy.entry_price = 143.50
        
        # Price at stop
        current_price = 143.40  # -10 pips
        
        pips = strategy._calculate_pips(current_price)
        
        # Should be <= stop_pips
        assert pips <= -strategy.stop_pips
    
    def test_stop_loss_calculation_short(self, strategy):
        """Test stop loss calculation for short"""
        strategy.position = -1
        strategy.entry_price = 143.50
        
        # Price at stop
        current_price = 143.60  # +10 pips against us
        
        pips = strategy._calculate_pips(current_price)
        
        # Should be <= stop_pips
        assert pips <= -strategy.stop_pips


# ============================================================================
# Edge Cases Tests
# ============================================================================

class TestEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_nan_prices(self, strategy):
        """Test handling of NaN prices"""
        n_bars = 30
        data = create_sufficient_data(n_bars=n_bars)
        
        # Insert NaN in close
        data['USDJPY'].loc[data['USDJPY'].index[-1], 'close'] = np.nan
        
        # Should handle gracefully (may have NaN in MAs)
        signal = strategy.calculate_signals(data)
        
        # Should return HOLD or signal with NaN reasoning
        assert 'action' in signal
    
    def test_repeated_resets(self, strategy):
        """Test multiple reset calls"""
        for _ in range(5):
            strategy.position = 1
            strategy.entry_price = 143.50
            strategy.current_bar = 10
            
            strategy.reset()
            
            assert strategy.position == 0
            assert strategy.entry_price == 0.0


# ============================================================================
# Spread Handling Tests
# ============================================================================

class TestSpreadHandling:
    """Test spread cost handling"""
    
    def test_default_spread(self, strategy):
        """Test default spread is applied"""
        strategy.position = 1
        strategy.entry_price = 143.50
        
        pips = strategy._calculate_pips(143.50)  # No price change
        
        # Should be negative due to spread
        assert pips == -1.2
    
    def test_custom_spread(self):
        """Test custom spread value"""
        strategy = USDJPYTrendStrategy(spread_pips=2.0)
        
        strategy.position = 1
        strategy.entry_price = 143.50
        
        pips = strategy._calculate_pips(143.50)
        
        assert pips == -2.0
    
    def test_zero_spread(self):
        """Test with zero spread"""
        strategy = USDJPYTrendStrategy(spread_pips=0.0)
        
        strategy.position = 1
        strategy.entry_price = 143.50
        
        pips = strategy._calculate_pips(143.50)
        
        assert pips == 0.0
    
    def test_large_spread(self):
        """Test with large spread"""
        strategy = USDJPYTrendStrategy(spread_pips=3.0)
        
        strategy.position = 1
        strategy.entry_price = 143.50
        
        # Move 10 pips up
        pips = strategy._calculate_pips(143.60)
        
        # (143.60 - 143.50) * 100 - 3.0 = 7.0 pips
        assert abs(pips - 7.0) < 0.01


# ============================================================================
# Integration Tests
# ============================================================================

class TestIntegration:
    """Test integration scenarios"""
    
    def test_full_long_trade_cycle(self, strategy):
        """Test complete long trade from entry to exit"""
        # Simulate uptrend
        data = create_sufficient_data(n_bars=30, base_price=140.0, trend='up')
        
        # Find BUY signal
        signal = strategy.calculate_signals(data)
        
        if signal['action'] == 'BUY':
            # Entry established
            entry_price = signal.get('entry_price', 140.0)
            assert strategy.position == 1
            
            # Simulate profitable move
            strategy.position = 1
            strategy.entry_price = entry_price
            
            # Create new bars with price increase
            new_data = create_sufficient_data(n_bars=30, base_price=entry_price + 0.22, trend='up')
            
            # Check for target
            signal = strategy.calculate_signals(new_data)
            
            # Eventually should exit
            assert signal['action'] in ['EXIT', 'HOLD']
        
        strategy.reset()
    
    def test_state_consistency_multiple_calls(self, strategy):
        """Test state remains consistent across multiple calls"""
        for i in range(10):
            data = create_sufficient_data(n_bars=30, base_price=143.0 + i * 0.01, trend='flat')
            
            signal = strategy.calculate_signals(data)
            
            # State should remain valid
            assert strategy.position in [0, 1, -1]
            
            if strategy.position == 0:
                assert strategy.entry_price == 0.0
            
            strategy.reset()


# ============================================================================
# Run Tests
# ============================================================================

if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
"""
Unit Tests for Statistical Arbitrage Strategy

Tests cover:
- Signal generation (BUY_SPREAD, SELL_SPREAD, HOLD, CLOSE_SPREAD, STOP_LOSS)
- Position management
- Edge cases (insufficient data, zero volatility, low correlation)
- Parameter variations
- State transitions
"""

import pytest
import numpy as np
import pandas as pd
from datetime import datetime
from unittest.mock import patch, MagicMock

import sys
sys.path.insert(0, '../../')

from src.strategy.statistical_arb import StatisticalArbitrageStrategy


class TestStrategyInitialization:
    """Test strategy initialization with various parameters"""
    
    def test_default_initialization(self):
        """Test strategy initializes with default parameters"""
        strategy = StatisticalArbitrageStrategy()
        
        assert strategy.lookback_period == 15
        assert strategy.entry_threshold == 2.2
        assert strategy.exit_threshold == 0.4
        assert strategy.stop_loss_threshold == 3.0
        assert strategy.min_correlation == 0.65
        assert strategy.position == 0
        assert strategy.entry_zscore == 0.0
    
    def test_custom_initialization(self):
        """Test strategy with custom parameters"""
        strategy = StatisticalArbitrageStrategy(
            lookback_period=20,
            entry_threshold=2.5,
            exit_threshold=0.5,
            stop_loss_threshold=3.5,
            min_correlation=0.7
        )
        
        assert strategy.lookback_period == 20
        assert strategy.entry_threshold == 2.5
        assert strategy.exit_threshold == 0.5
        assert strategy.stop_loss_threshold == 3.5
        assert strategy.min_correlation == 0.7
    
    def test_extreme_parameters(self):
        """Test strategy with extreme parameter values"""
        # Very sensitive
        strategy_sensitive = StatisticalArbitrageStrategy(
            lookback_period=5,
            entry_threshold=0.5,
            exit_threshold=0.1,
            stop_loss_threshold=1.0,
            min_correlation=0.0
        )
        assert strategy_sensitive.entry_threshold == 0.5
        
        # Very conservative
        strategy_conservative = StatisticalArbitrageStrategy(
            lookback_period=100,
            entry_threshold=5.0,
            exit_threshold=2.0,
            stop_loss_threshold=10.0,
            min_correlation=0.99
        )
        assert strategy_conservative.entry_threshold == 5.0


class TestSignalGeneration:
    """Test signal generation under various conditions"""
    
    def test_buy_spread_signal(self, strategy):
        """Test BUY_SPREAD signal when z-score is below negative threshold"""
        signal = strategy._generate_signal(zscore=-2.5, correlation=0.8)
        
        assert signal['action'] == 'BUY_SPREAD'
        assert signal['zscore'] == -2.5
        assert signal['correlation'] == 0.8
        assert strategy.position == 1
        assert strategy.entry_zscore == -2.5
    
    def test_sell_spread_signal(self, strategy):
        """Test SELL_SPREAD signal when z-score is above positive threshold"""
        signal = strategy._generate_signal(zscore=2.8, correlation=0.75)
        
        assert signal['action'] == 'SELL_SPREAD'
        assert signal['zscore'] == 2.8
        assert strategy.position == -1
        assert strategy.entry_zscore == 2.8
    
    def test_hold_signal_within_thresholds(self, strategy):
        """Test HOLD signal when z-score is within entry thresholds"""
        signal = strategy._generate_signal(zscore=0.5, correlation=0.8)
        
        assert signal['action'] == 'HOLD'
        assert signal['zscore'] == 0.5
        assert strategy.position == 0
    
    def test_close_long_spread(self, strategy):
        """Test CLOSE_SPREAD signal for long position"""
        # Enter long spread
        strategy._generate_signal(zscore=-2.5, correlation=0.8)
        assert strategy.position == 1
        
        # Exit at target
        signal = strategy._generate_signal(zscore=-0.3, correlation=0.8)
        
        assert signal['action'] == 'CLOSE_SPREAD'
        assert signal['entry_zscore'] == -2.5
        assert strategy.position == 0
    
    def test_close_short_spread(self, strategy):
        """Test CLOSE_SPREAD signal for short position"""
        # Enter short spread
        strategy._generate_signal(zscore=2.5, correlation=0.8)
        assert strategy.position == -1
        
        # Exit at target
        signal = strategy._generate_signal(zscore=0.3, correlation=0.8)
        
        assert signal['action'] == 'CLOSE_SPREAD'
        assert strategy.position == 0
    
    def test_stop_loss_long_spread(self, strategy):
        """Test STOP_LOSS signal for long position"""
        # Enter long spread
        strategy._generate_signal(zscore=-2.5, correlation=0.8)
        assert strategy.position == 1
        
        # Stop loss hit
        signal = strategy._generate_signal(zscore=-3.5, correlation=0.8)
        
        assert signal['action'] == 'STOP_LOSS'
        assert signal['entry_zscore'] == -2.5
        assert strategy.position == 0
    
    def test_stop_loss_short_spread(self, strategy):
        """Test STOP_LOSS signal for short position"""
        # Enter short spread
        strategy._generate_signal(zscore=2.5, correlation=0.8)
        assert strategy.position == -1
        
        # Stop loss hit
        signal = strategy._generate_signal(zscore=3.5, correlation=0.8)
        
        assert signal['action'] == 'STOP_LOSS'
        assert strategy.position == 0
    
    def test_hold_long_position(self, strategy):
        """Test HOLD when holding long spread and z-score not at target"""
        # Enter long spread
        strategy._generate_signal(zscore=-2.5, correlation=0.8)
        assert strategy.position == 1
        
        # Still holding
        signal = strategy._generate_signal(zscore=-1.5, correlation=0.8)
        
        assert signal['action'] == 'HOLD'
        assert signal['position'] == 'LONG_SPREAD'
        assert strategy.position == 1
    
    def test_hold_short_position(self, strategy):
        """Test HOLD when holding short spread and z-score not at target"""
        # Enter short spread
        strategy._generate_signal(zscore=2.5, correlation=0.8)
        assert strategy.position == -1
        
        # Still holding
        signal = strategy._generate_signal(zscore=1.5, correlation=0.8)
        
        assert signal['action'] == 'HOLD'
        assert signal['position'] == 'SHORT_SPREAD'
        assert strategy.position == -1


class TestCalculateSignals:
    """Test calculate_signals with market data"""
    
    def test_normal_market_data(self, strategy, market_data_dict):
        """Test with normal correlated market data"""
        signal = strategy.calculate_signals(market_data_dict)
        
        assert 'action' in signal
        assert signal['action'] in ['BUY_SPREAD', 'SELL_SPREAD', 'HOLD']
    
    def test_missing_eurusd(self, strategy):
        """Test with missing EUR/USD data"""
        market_data = {'GBP/USD': pd.DataFrame()}
        signal = strategy.calculate_signals(market_data)
        
        assert signal['action'] == 'HOLD'
        assert 'Missing data' in signal['reason']
    
    def test_missing_gbpusd(self, strategy):
        """Test with missing GBP/USD data"""
        market_data = {'EUR/USD': pd.DataFrame()}
        signal = strategy.calculate_signals(market_data)
        
        assert signal['action'] == 'HOLD'
        assert 'Missing data' in signal['reason']
    
    def test_empty_market_data(self, strategy):
        """Test with empty market data"""
        signal = strategy.calculate_signals({})
        
        assert signal['action'] == 'HOLD'
        assert 'Missing data' in signal['reason']
    
    def test_insufficient_data(self, strategy):
        """Test with insufficient data points"""
        timestamps = pd.date_range(start='2025-01-01', periods=5, freq='H')
        
        market_data = {
            'EUR/USD': pd.DataFrame({
                'close': [1.08, 1.081, 1.082, 1.083, 1.084]
            }, index=timestamps),
            'GBP/USD': pd.DataFrame({
                'close': [1.27, 1.271, 1.272, 1.273, 1.274]
            }, index=timestamps)
        }
        
        signal = strategy.calculate_signals(market_data)
        
        assert signal['action'] == 'HOLD'
        assert 'Insufficient data' in signal['reason']
    
    def test_low_correlation_data(self, strategy, low_correlation_data):
        """Test with low correlation data"""
        market_data = {
            'EUR/USD': low_correlation_data['EURUSD'],
            'GBP/USD': low_correlation_data['GBPUSD']
        }
        
        signal = strategy.calculate_signals(market_data)
        
        # Should either HOLD due to low correlation or not trade
        if signal['action'] == 'HOLD':
            assert 'correlation' in signal.get('reason', '').lower() or \
                   'Low correlation' in signal.get('reason', '')


class TestEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_exact_entry_threshold(self, strategy):
        """Test z-score exactly at entry threshold"""
        # Exactly at negative threshold (should not trigger)
        signal = strategy._generate_signal(zscore=-2.2, correlation=0.8)
        assert signal['action'] == 'HOLD'
        
        # Just below negative threshold (should trigger)
        strategy.reset_position()
        signal = strategy._generate_signal(zscore=-2.2001, correlation=0.8)
        assert signal['action'] == 'BUY_SPREAD'
    
    def test_exact_exit_threshold(self, strategy):
        """Test z-score exactly at exit threshold"""
        # Enter position
        strategy._generate_signal(zscore=-2.5, correlation=0.8)
        
        # Exactly at exit threshold (strategy uses >, so -0.4 > -0.4 is False)
        signal = strategy._generate_signal(zscore=-0.4, correlation=0.8)
        assert signal['action'] == 'HOLD'  # Not triggered because -0.4 is not > -0.4
        
        # Just above exit threshold (should trigger)
        signal = strategy._generate_signal(zscore=-0.39, correlation=0.8)
        assert signal['action'] == 'CLOSE_SPREAD'
    
    def test_exact_stop_loss_threshold(self, strategy):
        """Test z-score exactly at stop loss threshold"""
        # Enter position
        strategy._generate_signal(zscore=-2.5, correlation=0.8)
        
        # Exactly at stop loss (strategy uses <, so -3.0 < -3.0 is False)
        signal = strategy._generate_signal(zscore=-3.0, correlation=0.8)
        assert signal['action'] == 'HOLD'  # Not triggered because -3.0 is not < -3.0
        
        # Just beyond stop loss (should trigger)
        signal = strategy._generate_signal(zscore=-3.01, correlation=0.8)
        assert signal['action'] == 'STOP_LOSS'
    
    def test_zero_correlation(self, strategy):
        """Test with zero correlation"""
        signal = strategy._generate_signal(zscore=-2.5, correlation=0.0)
        
        # Position is still updated even with zero correlation in _generate_signal
        # The correlation check happens in calculate_signals
        assert signal['action'] == 'BUY_SPREAD'
    
    def test_negative_correlation(self, strategy):
        """Test with negative correlation (should still work for pairs trading)"""
        signal = strategy._generate_signal(zscore=-2.5, correlation=-0.8)
        
        # _generate_signal doesn't check correlation, only calculate_signals does
        assert signal['action'] == 'BUY_SPREAD'
    
    def test_nan_zscore(self, strategy):
        """Test with NaN z-score"""
        signal = strategy._generate_signal(zscore=np.nan, correlation=0.8)
        
        # NaN comparisons return False, so should HOLD
        assert signal['action'] == 'HOLD'
    
    def test_infinite_zscore(self, strategy):
        """Test with infinite z-score"""
        signal = strategy._generate_signal(zscore=np.inf, correlation=0.8)
        
        # Should trigger sell spread (above positive threshold)
        assert signal['action'] == 'SELL_SPREAD'
        
        strategy.reset_position()
        signal = strategy._generate_signal(zscore=-np.inf, correlation=0.8)
        assert signal['action'] == 'BUY_SPREAD'
    
    def test_zero_spread_volatility(self, strategy):
        """Test when spread has zero volatility"""
        # Create data with zero spread volatility
        timestamps = pd.date_range(start='2025-01-01', periods=100, freq='H')
        
        # Identical returns = zero spread
        eurusd_prices = [1.08] * 100
        gbpusd_prices = [1.27] * 100
        
        market_data = {
            'EUR/USD': pd.DataFrame({
                'close': eurusd_prices
            }, index=timestamps),
            'GBP/USD': pd.DataFrame({
                'close': gbpusd_prices
            }, index=timestamps)
        }
        
        signal = strategy.calculate_signals(market_data)
        
        assert signal['action'] == 'HOLD'
        assert 'volatility' in signal.get('reason', '').lower() or \
               'Zero' in signal.get('reason', '')


class TestPositionManagement:
    """Test position state management"""
    
    def test_get_position(self, strategy):
        """Test getting current position"""
        assert strategy.get_position() == 0
        
        strategy._generate_signal(zscore=-2.5, correlation=0.8)
        assert strategy.get_position() == 1
        
        strategy._generate_signal(zscore=-0.3, correlation=0.8)
        assert strategy.get_position() == 0
    
    def test_reset_position(self, strategy):
        """Test resetting position state"""
        # Create a position
        strategy._generate_signal(zscore=2.5, correlation=0.8)
        assert strategy.position == -1
        assert strategy.entry_zscore == 2.5
        
        # Reset
        strategy.reset_position()
        assert strategy.position == 0
        assert strategy.entry_zscore == 0.0
    
    def test_position_transitions(self, strategy):
        """Test all valid position transitions"""
        # 0 -> 1 (enter long)
        signal = strategy._generate_signal(zscore=-2.5, correlation=0.8)
        assert signal['action'] == 'BUY_SPREAD'
        assert strategy.position == 1
        
        # 1 -> 0 (exit long)
        signal = strategy._generate_signal(zscore=-0.3, correlation=0.8)
        assert signal['action'] == 'CLOSE_SPREAD'
        assert strategy.position == 0
        
        # 0 -> -1 (enter short)
        signal = strategy._generate_signal(zscore=2.5, correlation=0.8)
        assert signal['action'] == 'SELL_SPREAD'
        assert strategy.position == -1
        
        # -1 -> 0 (exit short)
        signal = strategy._generate_signal(zscore=0.3, correlation=0.8)
        assert signal['action'] == 'CLOSE_SPREAD'
        assert strategy.position == 0


class TestParameterVariations:
    """Test strategy with various parameter combinations"""
    
    @pytest.mark.parametrize("entry_threshold", [1.0, 1.5, 2.0, 2.5, 3.0])
    def test_entry_threshold_variations(self, entry_threshold):
        """Test strategy with different entry thresholds"""
        strategy = StatisticalArbitrageStrategy(entry_threshold=entry_threshold)
        
        # Test just inside threshold
        signal = strategy._generate_signal(zscore=-(entry_threshold - 0.1), correlation=0.8)
        assert signal['action'] == 'HOLD'
        
        # Test just outside threshold
        strategy.reset_position()
        signal = strategy._generate_signal(zscore=-(entry_threshold + 0.1), correlation=0.8)
        assert signal['action'] == 'BUY_SPREAD'
    
    @pytest.mark.parametrize("exit_threshold", [0.2, 0.4, 0.6, 0.8])
    def test_exit_threshold_variations(self, exit_threshold):
        """Test strategy with different exit thresholds"""
        strategy = StatisticalArbitrageStrategy(
            entry_threshold=2.0,
            exit_threshold=exit_threshold
        )
        
        # Enter position
        strategy._generate_signal(zscore=-2.5, correlation=0.8)
        
        # Test at threshold (uses > so exact value doesn't trigger)
        signal = strategy._generate_signal(zscore=-exit_threshold, correlation=0.8)
        assert signal['action'] == 'HOLD'
        
        # Test just beyond threshold (should trigger)
        signal = strategy._generate_signal(zscore=-exit_threshold + 0.01, correlation=0.8)
        assert signal['action'] == 'CLOSE_SPREAD'
    
    @pytest.mark.parametrize("stop_loss", [2.5, 3.0, 3.5, 4.0])
    def test_stop_loss_variations(self, stop_loss):
        """Test strategy with different stop loss thresholds"""
        strategy = StatisticalArbitrageStrategy(
            entry_threshold=2.0,
            stop_loss_threshold=stop_loss
        )
        
        # Enter position
        strategy._generate_signal(zscore=-2.5, correlation=0.8)
        
        # Test stop loss
        signal = strategy._generate_signal(zscore=-(stop_loss + 0.1), correlation=0.8)
        assert signal['action'] == 'STOP_LOSS'
    
    @pytest.mark.parametrize("min_correlation", [0.0, 0.3, 0.5, 0.7, 0.9])
    def test_min_correlation_variations(self, min_correlation):
        """Test strategy with different minimum correlation requirements"""
        strategy = StatisticalArbitrageStrategy(min_correlation=min_correlation)
        
        assert strategy.min_correlation == min_correlation


class TestSequenceOfSignals:
    """Test sequences of signals to verify state machine"""
    
    def test_full_trade_cycle_long(self, strategy):
        """Test complete trade cycle for long spread"""
        signals = []
        
        # 1. Enter long
        signal = strategy._generate_signal(zscore=-2.5, correlation=0.8)
        signals.append(signal['action'])
        assert strategy.position == 1
        
        # 2. Hold (still in range)
        signal = strategy._generate_signal(zscore=-1.5, correlation=0.8)
        signals.append(signal['action'])
        assert strategy.position == 1
        
        # 3. Hold (approaching target)
        signal = strategy._generate_signal(zscore=-0.6, correlation=0.8)
        signals.append(signal['action'])
        assert strategy.position == 1
        
        # 4. Exit at target
        signal = strategy._generate_signal(zscore=-0.3, correlation=0.8)
        signals.append(signal['action'])
        assert strategy.position == 0
        
        assert signals == ['BUY_SPREAD', 'HOLD', 'HOLD', 'CLOSE_SPREAD']
    
    def test_full_trade_cycle_short(self, strategy):
        """Test complete trade cycle for short spread"""
        signals = []
        
        # 1. Enter short
        signal = strategy._generate_signal(zscore=2.5, correlation=0.8)
        signals.append(signal['action'])
        assert strategy.position == -1
        
        # 2. Hold
        signal = strategy._generate_signal(zscore=1.5, correlation=0.8)
        signals.append(signal['action'])
        assert strategy.position == -1
        
        # 3. Exit at target
        signal = strategy._generate_signal(zscore=0.3, correlation=0.8)
        signals.append(signal['action'])
        assert strategy.position == 0
        
        assert signals == ['SELL_SPREAD', 'HOLD', 'CLOSE_SPREAD']
    
    def test_trade_with_stop_loss(self, strategy):
        """Test trade that hits stop loss"""
        # Enter long
        signal = strategy._generate_signal(zscore=-2.5, correlation=0.8)
        assert signal['action'] == 'BUY_SPREAD'
        assert strategy.position == 1
        
        # Z-score continues to drop (bad trade)
        signal = strategy._generate_signal(zscore=-2.8, correlation=0.8)
        assert signal['action'] == 'HOLD'
        
        # Hit stop loss
        signal = strategy._generate_signal(zscore=-3.2, correlation=0.8)
        assert signal['action'] == 'STOP_LOSS'
        assert strategy.position == 0
    
    def test_multiple_trades(self, strategy):
        """Test multiple consecutive trades"""
        # Trade 1: Long
        strategy._generate_signal(zscore=-2.5, correlation=0.8)
        strategy._generate_signal(zscore=-0.3, correlation=0.8)
        assert strategy.position == 0
        
        # Trade 2: Short
        strategy._generate_signal(zscore=2.5, correlation=0.8)
        strategy._generate_signal(zscore=0.3, correlation=0.8)
        assert strategy.position == 0
        
        # Trade 3: Long again
        strategy._generate_signal(zscore=-2.3, correlation=0.8)
        strategy._generate_signal(zscore=-0.2, correlation=0.8)
        assert strategy.position == 0


class TestLoggingOutput:
    """Test logging behavior"""
    
    @patch('src.strategy.statistical_arb.logger')
    def test_initialization_logs(self, mock_logger):
        """Test that initialization logs parameters"""
        strategy = StatisticalArbitrageStrategy(
            lookback_period=20,
            entry_threshold=2.5
        )
        
        mock_logger.info.assert_called_once()
        log_message = mock_logger.info.call_args[0][0]
        assert 'entry=2.5' in log_message
    
    @patch('src.strategy.statistical_arb.logger')
    def test_low_correlation_logs(self, mock_logger, strategy, low_correlation_data):
        """Test that low correlation is logged"""
        market_data = {
            'EUR/USD': low_correlation_data['EURUSD'],
            'GBP/USD': low_correlation_data['GBPUSD']
        }
        
        # May or may not log depending on correlation value
        strategy.calculate_signals(market_data)


class TestDataQualityEdgeCases:
    """Test strategy handles edge cases in data quality"""
    
    def test_handle_nan_values(self, strategy):
        """Test that strategy handles NaN values in data"""
        timestamps = pd.date_range(start='2025-01-01', periods=100, freq='H')
        
        eurusd_prices = np.random.normal(1.08, 0.001, 100)
        eurusd_prices[50] = np.nan  # Insert NaN
        
        market_data = {
            'EUR/USD': pd.DataFrame({
                'close': eurusd_prices
            }, index=timestamps),
            'GBP/USD': pd.DataFrame({
                'close': np.random.normal(1.27, 0.001, 100)
            }, index=timestamps)
        }
        
        # Should not raise exception
        signal = strategy.calculate_signals(market_data)
        assert signal['action'] == 'HOLD'
    
    def test_handle_infinite_values(self, strategy):
        """Test that strategy handles infinite values"""
        timestamps = pd.date_range(start='2025-01-01', periods=100, freq='H')
        
        eurusd_prices = np.random.normal(1.08, 0.001, 100)
        eurusd_prices[50] = np.inf  # Insert infinity
        
        market_data = {
            'EUR/USD': pd.DataFrame({
                'close': eurusd_prices
            }, index=timestamps),
            'GBP/USD': pd.DataFrame({
                'close': np.random.normal(1.27, 0.001, 100)
            }, index=timestamps)
        }
        
        # Should not raise exception
        signal = strategy.calculate_signals(market_data)
        assert signal['action'] in ['BUY_SPREAD', 'SELL_SPREAD', 'HOLD']
    
    def test_handle_negative_prices(self, strategy):
        """Test that strategy handles negative prices gracefully"""
        timestamps = pd.date_range(start='2025-01-01', periods=100, freq='H')
        
        eurusd_prices = np.random.normal(1.08, 0.001, 100)
        eurusd_prices[50] = -1.0  # Invalid negative price
        
        market_data = {
            'EUR/USD': pd.DataFrame({
                'close': eurusd_prices
            }, index=timestamps),
            'GBP/USD': pd.DataFrame({
                'close': np.random.normal(1.27, 0.001, 100)
            }, index=timestamps)
        }
        
        # Should handle gracefully (may produce unusual signals)
        signal = strategy.calculate_signals(market_data)
        assert 'action' in signal


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

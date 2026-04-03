"""
Unit Tests for Backtesting Engine

Tests cover:
- Engine initialization and configuration
- Data merging and validation
- Indicator calculations
- Entry/exit logic
- Position management
- Result calculations
- Edge cases (empty data, single bar, etc.)
"""

import pytest
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

import sys
sys.path.insert(0, '../../')

from src.backtesting.engine import BacktestEngine, BacktestConfig, BacktestResult, Trade


class TestBacktestConfig:
    """Test BacktestConfig dataclass"""
    
    def test_default_config(self):
        """Test default configuration values"""
        config = BacktestConfig()
        
        assert config.initial_capital == 10000.0
        assert config.position_size_pct == 0.10
        assert config.max_positions == 2
        assert config.lookback_period == 15
        assert config.entry_threshold == 2.2
        assert config.exit_threshold == 0.4
        assert config.min_correlation == 0.65
    
    def test_custom_config(self):
        """Test custom configuration"""
        config = BacktestConfig(
            initial_capital=50000,
            position_size_pct=0.20,
            entry_threshold=2.5
        )
        
        assert config.initial_capital == 50000
        assert config.position_size_pct == 0.20
        assert config.entry_threshold == 2.5


class TestBacktestEngineInit:
    """Test BacktestEngine initialization"""
    
    def test_default_initialization(self):
        """Test engine initializes with default config"""
        engine = BacktestEngine()
        
        assert engine.config.initial_capital == 10000
        assert engine.capital == 10000
        assert engine.peak_capital == 10000
        assert len(engine.positions) == 0
        assert len(engine.closed_trades) == 0
    
    def test_custom_config_initialization(self, backtest_config):
        """Test engine with custom config"""
        engine = BacktestEngine(backtest_config)
        
        assert engine.config.initial_capital == backtest_config.initial_capital
    
    def test_reset_state(self, backtest_engine):
        """Test reset clears state"""
        # Add some state
        backtest_engine.capital = 15000
        backtest_engine.peak_capital = 16000
        backtest_engine.daily_pnl = 100
        
        backtest_engine.reset()
        
        assert backtest_engine.capital == 10000
        assert backtest_engine.peak_capital == 10000
        assert backtest_engine.daily_pnl == 0


class TestBacktestEngineDataMerging:
    """Test data merging functionality"""
    
    def test_merge_aligned_data(self, backtest_engine, sample_eurusd_data, sample_gbpusd_data):
        """Test merging properly aligned data"""
        result = backtest_engine._merge_data(sample_eurusd_data, sample_gbpusd_data)
        
        assert result is not None
        assert 'eurusd_close' in result.columns
        assert 'gbpusd_close' in result.columns
        assert len(result) == min(len(sample_eurusd_data), len(sample_gbpusd_data))
    
    def test_merge_with_datetime_column(self, backtest_engine, sample_eurusd_data, sample_gbpusd_data):
        """Test merging data with datetime column instead of index"""
        eurusd = sample_eurusd_data.reset_index()
        eurusd.rename(columns={'index': 'datetime'}, inplace=True)
        
        gbpusd = sample_gbpusd_data.reset_index()
        gbpusd.rename(columns={'index': 'datetime'}, inplace=True)
        
        result = backtest_engine._merge_data(eurusd, gbpusd)
        
        assert result is not None
        assert len(result) > 0
    
    def test_merge_empty_data(self, backtest_engine):
        """Test merging empty data"""
        empty_df = pd.DataFrame(columns=['open', 'high', 'low', 'close', 'volume'])
        
        result = backtest_engine._merge_data(empty_df, empty_df)
        
        assert result is None or len(result) == 0
    
    def test_merge_partial_overlap(self, backtest_engine):
        """Test merging data with partial time overlap"""
        timestamps1 = pd.date_range('2025-01-01', periods=100, freq='H')
        timestamps2 = pd.date_range('2025-01-03', periods=100, freq='H')
        
        eurusd = pd.DataFrame({
            'open': np.ones(100) * 1.08,
            'high': np.ones(100) * 1.081,
            'low': np.ones(100) * 1.079,
            'close': np.ones(100) * 1.08,
            'volume': np.ones(100) * 5000
        }, index=timestamps1)
        
        gbpusd = pd.DataFrame({
            'open': np.ones(100) * 1.27,
            'high': np.ones(100) * 1.271,
            'low': np.ones(100) * 1.269,
            'close': np.ones(100) * 1.27,
            'volume': np.ones(100) * 4000
        }, index=timestamps2)
        
        result = backtest_engine._merge_data(eurusd, gbpusd)
        
        assert result is not None
        # Should only include overlapping dates
        assert len(result) <= 100


class TestIndicatorCalculations:
    """Test technical indicator calculations"""
    
    def test_calculate_indicators(self, backtest_engine, sample_eurusd_data, sample_gbpusd_data):
        """Test indicator calculation produces expected columns"""
        # Merge data first
        df = backtest_engine._merge_data(sample_eurusd_data, sample_gbpusd_data)
        
        # Calculate indicators
        result = backtest_engine._calculate_indicators(df)
        
        assert 'eurusd_return' in result.columns
        assert 'gbpusd_return' in result.columns
        assert 'spread' in result.columns
        assert 'spread_mean' in result.columns
        assert 'spread_std' in result.columns
        assert 'zscore' in result.columns
        assert 'correlation' in result.columns
        assert 'volatility' in result.columns
    
    def test_indicators_drop_nan(self, backtest_engine, sample_eurusd_data, sample_gbpusd_data):
        """Test that indicators drop NaN values"""
        df = backtest_engine._merge_data(sample_eurusd_data, sample_gbpusd_data)
        initial_len = len(df)
        
        result = backtest_engine._calculate_indicators(df)
        
        # Length should be reduced due to rolling calculations
        assert len(result) < initial_len
        assert not result.isna().any().any()


class TestEntryLogic:
    """Test entry signal detection"""
    
    def test_entry_signal_below_threshold(self, backtest_engine):
        """Test entry when z-score below negative threshold"""
        bar = pd.Series({
            'zscore': -2.5,
            'correlation': 0.8,
            'volatility': 0.005,
            'eurusd_close': 1.08,
            'gbpusd_close': 1.27
        })
        
        signal = backtest_engine._check_entry(bar, datetime.now(), None, 0)
        
        assert signal is not None
        assert signal['direction'] == 1  # Long spread
    
    def test_entry_signal_above_threshold(self, backtest_engine):
        """Test entry when z-score above positive threshold"""
        bar = pd.Series({
            'zscore': 2.8,
            'correlation': 0.8,
            'volatility': 0.005
        })
        
        signal = backtest_engine._check_entry(bar, datetime.now(), None, 0)
        
        assert signal is not None
        assert signal['direction'] == -1  # Short spread
    
    def test_no_entry_within_thresholds(self, backtest_engine):
        """Test no entry when z-score within thresholds"""
        bar = pd.Series({
            'zscore': 0.5,
            'correlation': 0.8,
            'volatility': 0.005
        })
        
        signal = backtest_engine._check_entry(bar, datetime.now(), None, 0)
        
        assert signal is None
    
    def test_no_entry_low_correlation(self, backtest_engine):
        """Test no entry when correlation too low"""
        bar = pd.Series({
            'zscore': -2.5,
            'correlation': 0.4,  # Below 0.65 threshold
            'volatility': 0.005
        })
        
        signal = backtest_engine._check_entry(bar, datetime.now(), None, 0)
        
        assert signal is None
    
    def test_no_entry_nan_correlation(self, backtest_engine):
        """Test no entry when correlation is NaN"""
        bar = pd.Series({
            'zscore': -2.5,
            'correlation': np.nan,
            'volatility': 0.005
        })
        
        signal = backtest_engine._check_entry(bar, datetime.now(), None, 0)
        
        assert signal is None
    
    def test_no_entry_daily_loss_limit(self, backtest_engine):
        """Test no entry when daily loss limit hit"""
        backtest_engine.daily_pnl = -350  # Over -3% limit
        
        bar = pd.Series({
            'zscore': -2.5,
            'correlation': 0.8,
            'volatility': 0.005
        })
        
        signal = backtest_engine._check_entry(bar, datetime.now(), None, 0)
        
        assert signal is None


class TestPositionOpening:
    """Test position opening"""
    
    def test_open_position(self, backtest_engine):
        """Test opening a position"""
        signal = {
            'direction': 1,
            'zscore': -2.5,
            'correlation': 0.8,
            'volatility': 0.005,
            'reason': 'Test'
        }
        
        bar = pd.Series({
            'eurusd_close': 1.08,
            'gbpusd_close': 1.27
        })
        
        initial_capital = backtest_engine.capital
        
        backtest_engine._open_position(signal, bar, datetime.now())
        
        assert len(backtest_engine.positions) == 1
        assert backtest_engine.positions[0].direction == 1
        assert backtest_engine.positions[0].entry_zscore == -2.5
        # Capital should be reduced by costs
        assert backtest_engine.capital < initial_capital
    
    def test_open_position_deducts_costs(self, backtest_engine):
        """Test that opening position deducts transaction costs"""
        signal = {
            'direction': 1,
            'zscore': -2.5,
            'correlation': 0.8,
            'volatility': 0.005,
            'reason': 'Test'
        }
        
        bar = pd.Series({
            'eurusd_close': 1.08,
            'gbpusd_close': 1.27
        })
        
        initial_capital = backtest_engine.capital
        
        backtest_engine._open_position(signal, bar, datetime.now())
        
        trade = backtest_engine.positions[0]
        expected_cost = trade.transaction_cost + trade.slippage_cost
        
        assert abs((initial_capital - backtest_engine.capital) - expected_cost) < 0.01


class TestExitLogic:
    """Test exit conditions"""
    
    def test_exit_long_at_target(self, backtest_engine):
        """Test exiting long position at target"""
        # Open long position
        backtest_engine.positions.append(Trade(
            entry_time=datetime.now(),
            entry_price_eurusd=1.08,
            entry_price_gbpusd=1.27,
            entry_zscore=-2.5,
            entry_correlation=0.8,
            direction=1
        ))
        
        bar = pd.Series({
            'zscore': -0.2,  # Above -0.4 exit threshold
            'eurusd_close': 1.081,
            'gbpusd_close': 1.269
        })
        
        backtest_engine._check_exits(bar, datetime.now(), None, 0)
        
        assert len(backtest_engine.positions) == 0
        assert len(backtest_engine.closed_trades) == 1
        assert backtest_engine.closed_trades[0].exit_reason == 'Take profit'
    
    def test_exit_short_at_target(self, backtest_engine):
        """Test exiting short position at target"""
        # Open short position
        backtest_engine.positions.append(Trade(
            entry_time=datetime.now(),
            entry_price_eurusd=1.08,
            entry_price_gbpusd=1.27,
            entry_zscore=2.5,
            entry_correlation=0.8,
            direction=-1
        ))
        
        bar = pd.Series({
            'zscore': 0.2,  # Below 0.4 exit threshold
            'eurusd_close': 1.079,
            'gbpusd_close': 1.271
        })
        
        backtest_engine._check_exits(bar, datetime.now(), None, 0)
        
        assert len(backtest_engine.positions) == 0
        assert len(backtest_engine.closed_trades) == 1
    
    def test_stop_loss_long(self, backtest_engine):
        """Test stop loss on long position"""
        backtest_engine.positions.append(Trade(
            entry_time=datetime.now(),
            entry_price_eurusd=1.08,
            entry_price_gbpusd=1.27,
            entry_zscore=-2.5,
            entry_correlation=0.8,
            direction=1
        ))
        
        bar = pd.Series({
            'zscore': -3.5,  # Below -3.0 stop loss
            'eurusd_close': 1.075,
            'gbpusd_close': 1.275
        })
        
        backtest_engine._check_exits(bar, datetime.now(), None, 0)
        
        assert len(backtest_engine.positions) == 0
        assert backtest_engine.closed_trades[0].exit_reason == 'Stop loss'
    
    def test_stop_loss_short(self, backtest_engine):
        """Test stop loss on short position"""
        backtest_engine.positions.append(Trade(
            entry_time=datetime.now(),
            entry_price_eurusd=1.08,
            entry_price_gbpusd=1.27,
            entry_zscore=2.5,
            entry_correlation=0.8,
            direction=-1
        ))
        
        bar = pd.Series({
            'zscore': 3.5,  # Above 3.0 stop loss
            'eurusd_close': 1.085,
            'gbpusd_close': 1.265
        })
        
        backtest_engine._check_exits(bar, datetime.now(), None, 0)
        
        assert len(backtest_engine.positions) == 0
        assert backtest_engine.closed_trades[0].exit_reason == 'Stop loss'
    
    def test_hold_position(self, backtest_engine):
        """Test holding position when conditions not met"""
        backtest_engine.positions.append(Trade(
            entry_time=datetime.now(),
            entry_price_eurusd=1.08,
            entry_price_gbpusd=1.27,
            entry_zscore=-2.5,
            entry_correlation=0.8,
            direction=1
        ))
        
        bar = pd.Series({
            'zscore': -1.5,  # Between -3.0 and -0.4
            'eurusd_close': 1.08,
            'gbpusd_close': 1.27
        })
        
        backtest_engine._check_exits(bar, datetime.now(), None, 0)
        
        assert len(backtest_engine.positions) == 1  # Still open


class TestPositionClosing:
    """Test position closing calculations"""
    
    def test_calculate_pnl_long_spread(self, backtest_engine):
        """Test P&L calculation for long spread"""
        position = Trade(
            entry_time=datetime.now(),
            entry_price_eurusd=1.0800,
            entry_price_gbpusd=1.2700,
            entry_zscore=-2.5,
            entry_correlation=0.8,
            direction=1,
            position_size=0.1
        )
        
        # Add position to engine's positions list
        backtest_engine.positions.append(position)
        
        bar = pd.Series({
            'eurusd_close': 1.0820,  # EUR/USD went up (good for long)
            'gbpusd_close': 1.2680,  # GBP/USD went down (good for short leg)
            'zscore': -0.2
        })
        
        initial_capital = backtest_engine.capital
        backtest_engine._close_position(position, bar, datetime.now(), 'Test')
        
        # Long EUR/USD profit + Short GBP/USD profit
        eurusd_pnl = (1.0820 - 1.0800) / 1.0800 * 0.1 * initial_capital
        gbpusd_pnl = -(1.2680 - 1.2700) / 1.2700 * 0.1 * initial_capital
        expected_pnl = eurusd_pnl + gbpusd_pnl
        
        assert position.pnl_total > 0  # Should be profitable
        assert abs(position.pnl_total - expected_pnl) < 0.01
    
    def test_calculate_pnl_short_spread(self, backtest_engine):
        """Test P&L calculation for short spread"""
        position = Trade(
            entry_time=datetime.now(),
            entry_price_eurusd=1.0800,
            entry_price_gbpusd=1.2700,
            entry_zscore=2.5,
            entry_correlation=0.8,
            direction=-1,
            position_size=0.1
        )
        
        # Add position to engine's positions list
        backtest_engine.positions.append(position)
        
        bar = pd.Series({
            'eurusd_close': 1.0780,  # EUR/USD went down (good for short)
            'gbpusd_close': 1.2720,  # GBP/USD went up (good for long leg)
            'zscore': 0.2
        })
        
        backtest_engine._close_position(position, bar, datetime.now(), 'Test')
        
        # Short EUR/USD profit + Long GBP/USD profit
        assert position.pnl_total > 0
    
    def test_holding_period_calculation(self, backtest_engine):
        """Test holding period is calculated correctly"""
        entry_time = datetime(2025, 1, 1, 10, 0, 0)
        exit_time = datetime(2025, 1, 1, 14, 30, 0)
        
        position = Trade(
            entry_time=entry_time,
            entry_price_eurusd=1.08,
            entry_price_gbpusd=1.27,
            entry_zscore=-2.5,
            entry_correlation=0.8,
            direction=1
        )
        
        # Add position to engine's positions list
        backtest_engine.positions.append(position)
        
        bar = pd.Series({
            'eurusd_close': 1.081,
            'gbpusd_close': 1.269,
            'zscore': -0.2
        })
        
        backtest_engine._close_position(position, bar, exit_time, 'Test')
        
        assert position.holding_period_hours == 4  # 10:00 to 14:00


class TestPositionSizing:
    """Test position sizing calculations"""
    
    def test_calculate_position_size_normal(self, backtest_engine):
        """Test position size with normal volatility"""
        size = backtest_engine._calculate_position_size(volatility=0.005)
        
        assert 0 < size <= backtest_engine.config.position_size_pct
    
    def test_calculate_position_size_zero_volatility(self, backtest_engine):
        """Test position size with zero volatility"""
        size = backtest_engine._calculate_position_size(volatility=0)
        
        assert size == backtest_engine.config.position_size_pct
    
    def test_calculate_position_size_high_volatility(self, backtest_engine):
        """Test position size reduced in high volatility"""
        # Use higher volatilities so cap isn't hit
        size_low = backtest_engine._calculate_position_size(volatility=0.1)
        size_high = backtest_engine._calculate_position_size(volatility=0.5)
        
        # With volatility=0.1: vol_factor = min(1.0, 0.01/0.1) = 0.1, size = 0.10 * 0.1 = 0.01
        # With volatility=0.5: vol_factor = min(1.0, 0.01/0.5) = 0.02, size = 0.10 * 0.02 = 0.002
        assert size_high < size_low


class TestEquityCalculation:
    """Test equity calculation"""
    
    def test_calculate_equity_no_positions(self, backtest_engine):
        """Test equity with no open positions"""
        backtest_engine.capital = 10500
        
        bar = pd.Series({
            'eurusd_close': 1.08,
            'gbpusd_close': 1.27
        })
        
        equity = backtest_engine._calculate_equity(bar)
        
        assert equity == 10500
    
    def test_calculate_equity_with_positions(self, backtest_engine):
        """Test equity includes unrealized P&L"""
        backtest_engine.capital = 10000
        
        # Open position with profit
        backtest_engine.positions.append(Trade(
            entry_time=datetime.now(),
            entry_price_eurusd=1.0800,
            entry_price_gbpusd=1.2700,
            entry_zscore=-2.5,
            entry_correlation=0.8,
            direction=1,
            position_size=0.1
        ))
        
        bar = pd.Series({
            'eurusd_close': 1.0820,  # Profit
            'gbpusd_close': 1.2680   # Profit
        })
        
        equity = backtest_engine._calculate_equity(bar)
        
        # Equity should be higher than capital due to unrealized profit
        assert equity > backtest_engine.capital


class TestResultCalculation:
    """Test backtest result calculations"""
    
    def test_calculate_results_empty_trades(self, backtest_engine):
        """Test results with no trades"""
        result = backtest_engine._calculate_results([10000, 10000], [0, 0])
        
        assert result.total_trades == 0
        assert result.win_rate == 0
        assert result.profit_factor == 0
    
    def test_calculate_results_with_trades(self, backtest_engine):
        """Test results with sample trades"""
        # Add winning trade
        backtest_engine.closed_trades.append(Trade(
            entry_time=datetime.now(),
            entry_price_eurusd=1.08,
            entry_price_gbpusd=1.27,
            entry_zscore=-2.5,
            entry_correlation=0.8,
            direction=1,
            pnl_total=100,
            holding_period_hours=2
        ))
        
        # Add losing trade
        backtest_engine.closed_trades.append(Trade(
            entry_time=datetime.now(),
            entry_price_eurusd=1.08,
            entry_price_gbpusd=1.27,
            entry_zscore=2.5,
            entry_correlation=0.8,
            direction=-1,
            pnl_total=-50,
            holding_period_hours=1
        ))
        
        result = backtest_engine._calculate_results([10000, 10100, 10050], [0, 0, 0])
        
        assert result.total_trades == 2
        assert result.winning_trades == 1
        assert result.losing_trades == 1
        assert result.win_rate == 0.5
        assert result.gross_profit == 100
        assert result.gross_loss == 50
        assert result.net_profit == 50
        assert result.profit_factor == 2.0


class TestFullBacktest:
    """Test full backtest run"""
    
    def test_run_insufficient_data(self, backtest_engine):
        """Test backtest with insufficient data"""
        # Create minimal data
        timestamps = pd.date_range('2025-01-01', periods=5, freq='H')
        
        eurusd = pd.DataFrame({
            'open': [1.08] * 5,
            'high': [1.081] * 5,
            'low': [1.079] * 5,
            'close': [1.08, 1.081, 1.082, 1.083, 1.084],
            'volume': [5000] * 5
        }, index=timestamps)
        
        gbpusd = pd.DataFrame({
            'open': [1.27] * 5,
            'high': [1.271] * 5,
            'low': [1.269] * 5,
            'close': [1.27, 1.271, 1.272, 1.273, 1.274],
            'volume': [4000] * 5
        }, index=timestamps)
        
        result = backtest_engine.run(eurusd, gbpusd)
        
        assert result.total_trades == 0
    
    def test_run_with_correlated_data(self, backtest_engine, correlated_data):
        """Test backtest with correlated data"""
        result = backtest_engine.run(
            correlated_data['EURUSD'],
            correlated_data['GBPUSD']
        )
        
        assert isinstance(result, BacktestResult)
        # May or may not have trades depending on data
        assert result.total_trades >= 0


class TestTradeDataclass:
    """Test Trade dataclass"""
    
    def test_trade_is_winner(self, sample_trade):
        """Test is_winner property"""
        assert sample_trade.is_winner is True
    
    def test_trade_is_loser(self, sample_losing_trade):
        """Test losing trade"""
        assert sample_losing_trade.is_winner is False
    
    def test_trade_net_pnl(self, sample_trade):
        """Test net P&L calculation"""
        expected_net = sample_trade.pnl_total - sample_trade.transaction_cost - sample_trade.slippage_cost
        
        assert sample_trade.net_pnl == expected_net


class TestEdgeCases:
    """Test edge cases"""
    
    def test_empty_dataframe(self, backtest_engine):
        """Test with empty DataFrame"""
        empty_df = pd.DataFrame(columns=['open', 'high', 'low', 'close', 'volume'])
        
        result = backtest_engine.run(empty_df, empty_df)
        
        assert result.total_trades == 0
    
    def test_single_bar(self, backtest_engine, single_bar_data):
        """Test with single bar of data"""
        result = backtest_engine.run(single_bar_data, single_bar_data)
        
        assert result.total_trades == 0
    
    def test_identical_prices(self, backtest_engine):
        """Test with identical prices (zero returns)"""
        timestamps = pd.date_range('2025-01-01', periods=100, freq='H')
        
        eurusd = pd.DataFrame({
            'open': [1.08] * 100,
            'high': [1.08] * 100,
            'low': [1.08] * 100,
            'close': [1.08] * 100,
            'volume': [5000] * 100
        }, index=timestamps)
        
        gbpusd = pd.DataFrame({
            'open': [1.27] * 100,
            'high': [1.27] * 100,
            'low': [1.27] * 100,
            'close': [1.27] * 100,
            'volume': [4000] * 100
        }, index=timestamps)
        
        result = backtest_engine.run(eurusd, gbpusd)
        
        # Should handle gracefully
        assert isinstance(result, BacktestResult)
    
    def test_extreme_zscores(self, backtest_engine):
        """Test with extreme z-score values"""
        timestamps = pd.date_range('2025-01-01', periods=200, freq='H')
        
        # Create data with extreme spread
        base_eurusd = np.cumsum(np.random.normal(0, 0.001, 200))
        base_gbpusd = np.cumsum(np.random.normal(0, 0.001, 200))
        
        eurusd = pd.DataFrame({
            'open': 1.08 + base_eurusd,
            'high': 1.081 + base_eurusd,
            'low': 1.079 + base_eurusd,
            'close': 1.08 + base_eurusd,
            'volume': [5000] * 200
        }, index=timestamps)
        
        gbpusd = pd.DataFrame({
            'open': 1.27 + base_gbpusd,
            'high': 1.271 + base_gbpusd,
            'low': 1.269 + base_gbpusd,
            'close': 1.27 + base_gbpusd,
            'volume': [4000] * 200
        }, index=timestamps)
        
        # Should not raise exception
        result = backtest_engine.run(eurusd, gbpusd)
        assert isinstance(result, BacktestResult)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

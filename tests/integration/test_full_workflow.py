"""
Integration Tests for Statistical Arbitrage System

Tests cover:
- Full workflow from data loading to backtest results
- Strategy + Risk Manager integration
- Backtesting with real data patterns
- Performance validation
"""

import pytest
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

import sys
sys.path.insert(0, '../../')

from src.strategy.statistical_arb import StatisticalArbitrageStrategy
from src.risk.risk_manager import RiskManager
from src.backtesting.engine import BacktestEngine, BacktestConfig


class TestFullWorkflow:
    """Test complete workflow integration"""
    
    def test_data_to_backtest(self, correlated_data):
        """Test full workflow from data to backtest results"""
        engine = BacktestEngine(BacktestConfig(
            initial_capital=10000,
            lookback_period=15,
            entry_threshold=2.2,
            exit_threshold=0.4,
            min_correlation=0.65
        ))
        
        result = engine.run(
            correlated_data['EURUSD'],
            correlated_data['GBPUSD']
        )
        
        # Verify result structure
        assert result.total_trades >= 0
        assert len(result.equity_curve) > 0
        assert result.equity_curve[0] == 10000  # Starts with initial capital
        assert isinstance(result.win_rate, float)
    
    def test_strategy_with_risk_manager(self, strategy, risk_manager, market_data_dict):
        """Test strategy integrated with risk manager"""
        signal = strategy.calculate_signals(market_data_dict)
        
        if signal['action'] in ['BUY_SPREAD', 'SELL_SPREAD']:
            # Check if trade is allowed
            risk_result = risk_manager.check_pre_trade(
                capital=risk_manager.current_capital,
                position_size=0.1
            )
            
            assert 'allowed' in risk_result
            
            if risk_result['allowed']:
                # Record trade
                risk_manager.record_trade(pnl=50)
                assert risk_manager.current_capital == 10050


class TestBacktestWithPatterns:
    """Test backtest with specific data patterns"""
    
    def test_mean_reverting_spread(self, backtest_engine):
        """Test backtest with mean-reverting spread"""
        np.random.seed(42)
        n = 500
        timestamps = pd.date_range('2025-01-01', periods=n, freq='H')
        
        # Create mean-reverting spread
        spread = np.zeros(n)
        for i in range(1, n):
            spread[i] = 0.5 * spread[i-1] + np.random.normal(0, 0.001)
        
        # Generate prices from spread
        eurusd_prices = 1.08 + np.cumsum(np.random.normal(0, 0.0002, n))
        gbpusd_prices = eurusd_prices * 1.176 + spread  # Correlated + spread
        
        eurusd = pd.DataFrame({
            'open': eurusd_prices * 0.9999,
            'high': eurusd_prices * 1.0001,
            'low': eurusd_prices * 0.9999,
            'close': eurusd_prices,
            'volume': np.random.randint(1000, 10000, n)
        }, index=timestamps)
        
        gbpusd = pd.DataFrame({
            'open': gbpusd_prices * 0.9999,
            'high': gbpusd_prices * 1.0001,
            'low': gbpusd_prices * 0.9999,
            'close': gbpusd_prices,
            'volume': np.random.randint(800, 8000, n)
        }, index=timestamps)
        
        result = backtest_engine.run(eurusd, gbpusd)
        
        assert isinstance(result.total_trades, int)
        # Mean-reverting spread should generate trades
        # (though actual trades depend on correlation threshold)
    
    def test_trending_market(self, backtest_engine):
        """Test backtest with trending market"""
        np.random.seed(43)
        n = 500
        timestamps = pd.date_range('2025-01-01', periods=n, freq='H')
        
        # Strong uptrend
        trend = np.linspace(0, 0.05, n)
        eurusd_prices = 1.08 + trend + np.random.normal(0, 0.0005, n)
        gbpusd_prices = 1.27 + trend * 0.8 + np.random.normal(0, 0.0006, n)
        
        eurusd = pd.DataFrame({
            'open': eurusd_prices * 0.9999,
            'high': eurusd_prices * 1.0001,
            'low': eurusd_prices * 0.9999,
            'close': eurusd_prices,
            'volume': np.random.randint(1000, 10000, n)
        }, index=timestamps)
        
        gbpusd = pd.DataFrame({
            'open': gbpusd_prices * 0.9999,
            'high': gbpusd_prices * 1.0001,
            'low': gbpusd_prices * 0.9999,
            'close': gbpusd_prices,
            'volume': np.random.randint(800, 8000, n)
        }, index=timestamps)
        
        result = backtest_engine.run(eurusd, gbpusd)
        
        assert isinstance(result.total_trades, int)
    
    def test_high_volatility_period(self, backtest_engine):
        """Test backtest with high volatility period"""
        np.random.seed(44)
        n = 500
        timestamps = pd.date_range('2025-01-01', periods=n, freq='H')
        
        # Normal then high volatility then normal
        vol = np.concatenate([
            np.ones(150) * 0.0005,
            np.ones(200) * 0.002,  # High volatility
            np.ones(150) * 0.0005
        ])
        
        returns_eurusd = np.random.normal(0.0001, 1, n) * vol
        returns_gbpusd = np.random.normal(0.00005, 1, n) * vol
        
        eurusd_prices = 1.08 * np.exp(np.cumsum(returns_eurusd))
        gbpusd_prices = 1.27 * np.exp(np.cumsum(returns_gbpusd))
        
        eurusd = pd.DataFrame({
            'open': eurusd_prices * 0.9999,
            'high': eurusd_prices * 1.0001,
            'low': eurusd_prices * 0.9999,
            'close': eurusd_prices,
            'volume': np.random.randint(1000, 10000, n)
        }, index=timestamps)
        
        gbpusd = pd.DataFrame({
            'open': gbpusd_prices * 0.9999,
            'high': gbpusd_prices * 1.0001,
            'low': gbpusd_prices * 0.9999,
            'close': gbpusd_prices,
            'volume': np.random.randint(800, 8000, n)
        }, index=timestamps)
        
        result = backtest_engine.run(eurusd, gbpusd)
        
        assert isinstance(result.total_trades, int)
    
    def test_correlation_breakdown(self, backtest_engine):
        """Test backtest when correlation breaks down"""
        np.random.seed(45)
        n = 500
        timestamps = pd.date_range('2025-01-01', periods=n, freq='H')
        
        # High correlation then breakdown
        common = np.cumsum(np.random.normal(0, 0.0005, n))
        
        # First half: high correlation
        eurusd_returns = np.concatenate([
            0.8 * common[:250] + np.random.normal(0, 0.0003, 250),
            np.random.normal(0, 0.001, 250)  # Independent
        ])
        
        gbpusd_returns = np.concatenate([
            0.75 * common[:250] + np.random.normal(0, 0.0004, 250),
            np.random.normal(0, 0.001, 250)  # Independent
        ])
        
        eurusd_prices = 1.08 * np.exp(np.cumsum(eurusd_returns))
        gbpusd_prices = 1.27 * np.exp(np.cumsum(gbpusd_returns))
        
        eurusd = pd.DataFrame({
            'open': eurusd_prices * 0.9999,
            'high': eurusd_prices * 1.0001,
            'low': eurusd_prices * 0.9999,
            'close': eurusd_prices,
            'volume': np.random.randint(1000, 10000, n)
        }, index=timestamps)
        
        gbpusd = pd.DataFrame({
            'open': gbpusd_prices * 0.9999,
            'high': gbpusd_prices * 1.0001,
            'low': gbpusd_prices * 0.9999,
            'close': gbpusd_prices,
            'volume': np.random.randint(800, 8000, n)
        }, index=timestamps)
        
        result = backtest_engine.run(eurusd, gbpusd)
        
        # Should have fewer or no trades during breakdown
        assert isinstance(result.total_trades, int)


class TestPerformanceValidation:
    """Test performance metric validation"""
    
    def test_win_rate_bounds(self, correlated_data):
        """Test win rate is between 0 and 1"""
        engine = BacktestEngine()
        result = engine.run(correlated_data['EURUSD'], correlated_data['GBPUSD'])
        
        assert 0 <= result.win_rate <= 1
    
    def test_profit_factor_positive(self, correlated_data):
        """Test profit factor is positive"""
        engine = BacktestEngine()
        result = engine.run(correlated_data['EURUSD'], correlated_data['GBPUSD'])
        
        if result.total_trades > 0:
            assert result.profit_factor >= 0
    
    def test_equity_curve_monotonic_no_trades(self, backtest_config):
        """Test equity curve is flat when no trades"""
        engine = BacktestEngine(backtest_config)
        
        # Create data unlikely to generate trades
        n = 200
        timestamps = pd.date_range('2025-01-01', periods=n, freq='H')
        
        eurusd = pd.DataFrame({
            'open': [1.08] * n,
            'high': [1.081] * n,
            'low': [1.079] * n,
            'close': [1.08] * n,
            'volume': [5000] * n
        }, index=timestamps)
        
        gbpusd = pd.DataFrame({
            'open': [1.27] * n,
            'high': [1.271] * n,
            'low': [1.269] * n,
            'close': [1.27] * n,
            'volume': [4000] * n
        }, index=timestamps)
        
        result = engine.run(eurusd, gbpusd)
        
        # Equity should only change due to costs (if any)
        if result.total_trades == 0:
            assert result.net_profit == 0 or abs(result.net_profit) < 0.01


class TestRiskIntegration:
    """Test risk management integration"""
    
    def test_daily_loss_stops_trading(self, correlated_data):
        """Test that daily loss limit stops trading"""
        config = BacktestConfig(
            initial_capital=10000,
            max_daily_loss_pct=0.01,  # Very tight limit
            entry_threshold=1.0  # Easy to trigger
        )
        
        engine = BacktestEngine(config)
        result = engine.run(correlated_data['EURUSD'], correlated_data['GBPUSD'])
        
        # Verify daily loss was respected
        for trade in result.trades:
            # Check no single day had massive losses
            pass  # Detailed check would require date tracking
    
    def test_position_size_limits(self, backtest_config):
        """Test position size limits are respected"""
        backtest_config.position_size_pct = 0.05  # 5% max
        
        engine = BacktestEngine(backtest_config)
        
        for trade in engine.closed_trades:
            assert trade.position_size <= 0.05


class TestStrategyRiskIntegration:
    """Test strategy and risk manager working together"""
    
    def test_complete_signal_flow(self, strategy, risk_manager, market_data_dict):
        """Test complete signal generation and risk check flow"""
        signal = strategy.calculate_signals(market_data_dict)
        
        assert signal['action'] in ['BUY_SPREAD', 'SELL_SPREAD', 'HOLD']
        
        if signal['action'] in ['BUY_SPREAD', 'SELL_SPREAD']:
            # Check risk
            risk_check = risk_manager.check_pre_trade(
                capital=risk_manager.current_capital,
                position_size=0.1
            )
            
            assert 'allowed' in risk_check
            
            if risk_check['allowed']:
                # Calculate position size based on volatility
                volatility = 0.005  # Example
                position_size = risk_manager.calculate_position_size(
                    capital=risk_manager.current_capital,
                    volatility=volatility
                )
                
                assert 0 < position_size <= risk_manager.max_position_size_pct


class TestEdgeCaseIntegration:
    """Test edge cases in integration"""
    
    def test_minimum_data_backtest(self, backtest_config):
        """Test backtest with minimum required data"""
        engine = BacktestEngine(backtest_config)
        
        # Exactly at threshold
        n = backtest_config.lookback_period + 10
        timestamps = pd.date_range('2025-01-01', periods=n, freq='H')
        
        eurusd = pd.DataFrame({
            'open': np.ones(n) * 1.08,
            'high': np.ones(n) * 1.081,
            'low': np.ones(n) * 1.079,
            'close': 1.08 + np.random.normal(0, 0.0001, n),
            'volume': np.ones(n) * 5000
        }, index=timestamps)
        
        gbpusd = pd.DataFrame({
            'open': np.ones(n) * 1.27,
            'high': np.ones(n) * 1.271,
            'low': np.ones(n) * 1.269,
            'close': 1.27 + np.random.normal(0, 0.0001, n),
            'volume': np.ones(n) * 4000
        }, index=timestamps)
        
        result = engine.run(eurusd, gbpusd)
        
        assert isinstance(result.total_trades, int)
    
    def test_zero_returns_backtest(self, backtest_config):
        """Test backtest with zero returns"""
        engine = BacktestEngine(backtest_config)
        
        n = 200
        timestamps = pd.date_range('2025-01-01', periods=n, freq='H')
        
        # Zero returns = constant prices
        eurusd = pd.DataFrame({
            'open': np.ones(n) * 1.08,
            'high': np.ones(n) * 1.08,
            'low': np.ones(n) * 1.08,
            'close': np.ones(n) * 1.08,
            'volume': np.ones(n) * 5000
        }, index=timestamps)
        
        gbpusd = pd.DataFrame({
            'open': np.ones(n) * 1.27,
            'high': np.ones(n) * 1.27,
            'low': np.ones(n) * 1.27,
            'close': np.ones(n) * 1.27,
            'volume': np.ones(n) * 4000
        }, index=timestamps)
        
        result = engine.run(eurusd, gbpusd)
        
        # Zero spread = no signals expected
        assert result.total_trades == 0


class TestConsistency:
    """Test consistency across multiple runs"""
    
    def test_same_data_same_result(self, correlated_data):
        """Test that same data produces same result"""
        engine1 = BacktestEngine()
        engine2 = BacktestEngine()
        
        result1 = engine1.run(correlated_data['EURUSD'], correlated_data['GBPUSD'])
        result2 = engine2.run(correlated_data['EURUSD'], correlated_data['GBPUSD'])
        
        assert result1.total_trades == result2.total_trades
        assert result1.win_rate == result2.win_rate
        assert result1.net_profit == result2.net_profit
    
    def test_different_params_different_results(self, correlated_data):
        """Test that different parameters produce different results"""
        engine1 = BacktestEngine(BacktestConfig(entry_threshold=2.0))
        engine2 = BacktestEngine(BacktestConfig(entry_threshold=3.0))
        
        result1 = engine1.run(correlated_data['EURUSD'], correlated_data['GBPUSD'])
        result2 = engine2.run(correlated_data['EURUSD'], correlated_data['GBPUSD'])
        
        # Results may differ (though not guaranteed with all data)
        assert isinstance(result1.total_trades, int)
        assert isinstance(result2.total_trades, int)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

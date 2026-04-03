"""
Unit Tests for Risk Manager

Tests cover:
- Pre-trade checks
- Position sizing
- Daily/weekly/drawdown limits
- Edge cases (zero capital, extreme values)
- Reset functionality
"""

import pytest
import numpy as np
from datetime import datetime
from unittest.mock import patch

import sys
sys.path.insert(0, '../../')

from src.risk.risk_manager import RiskManager


class TestRiskManagerInitialization:
    """Test risk manager initialization"""
    
    def test_default_initialization(self):
        """Test with default parameters"""
        rm = RiskManager()
        
        assert rm.max_daily_loss_pct == 0.03
        assert rm.max_weekly_loss_pct == 0.05
        assert rm.max_drawdown_pct == 0.10
        assert rm.max_position_size_pct == 0.10
        assert rm.initial_capital == 10000
        assert rm.current_capital == 10000
        assert rm.peak_capital == 10000
        assert rm.daily_pnl == 0.0
        assert rm.weekly_pnl == 0.0
    
    def test_custom_initialization(self):
        """Test with custom parameters"""
        rm = RiskManager(
            max_daily_loss_pct=0.02,
            max_weekly_loss_pct=0.03,
            max_drawdown_pct=0.05,
            max_position_size_pct=0.05,
            initial_capital=5000
        )
        
        assert rm.max_daily_loss_pct == 0.02
        assert rm.max_weekly_loss_pct == 0.03
        assert rm.max_drawdown_pct == 0.05
        assert rm.max_position_size_pct == 0.05
        assert rm.initial_capital == 5000
        assert rm.current_capital == 5000


class TestPreTradeChecks:
    """Test pre-trade validation"""
    
    def test_allow_trade_within_limits(self, risk_manager):
        """Test trade is allowed when within all limits"""
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.05)
        
        assert result['allowed'] is True
        assert 'Trade allowed' in result['reason']
    
    def test_reject_daily_loss_limit(self, risk_manager):
        """Test trade rejected when daily loss limit hit"""
        # Simulate daily loss
        risk_manager.daily_pnl = -350  # -3.5% of 10000
        
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.05)
        
        assert result['allowed'] is False
        assert result['metric'] == 'daily_loss'
        assert 'Daily loss limit' in result['reason']
    
    def test_reject_weekly_loss_limit(self, risk_manager):
        """Test trade rejected when weekly loss limit hit"""
        risk_manager.weekly_pnl = -550  # -5.5% of 10000
        
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.05)
        
        assert result['allowed'] is False
        assert result['metric'] == 'weekly_loss'
        assert 'Weekly loss limit' in result['reason']
    
    def test_reject_drawdown_limit(self, risk_manager):
        """Test trade rejected when drawdown limit hit"""
        # Simulate drawdown by reducing capital
        risk_manager.peak_capital = 11000
        risk_manager.current_capital = 9500  # ~13.6% drawdown
        
        result = risk_manager.check_pre_trade(capital=9500, position_size=0.05)
        
        assert result['allowed'] is False
        assert result['metric'] == 'drawdown'
        assert 'Drawdown limit' in result['reason']
    
    def test_reject_position_size_limit(self, risk_manager):
        """Test trade rejected when position size too large"""
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.15)
        
        assert result['allowed'] is False
        assert result['metric'] == 'position_size'
        assert 'Position size' in result['reason']
    
    def test_allow_trade_at_exact_limit(self, risk_manager):
        """Test trade allowed at exact limit"""
        # Position size exactly at limit
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.10)
        
        assert result['allowed'] is True
    
    def test_check_updates_capital(self, risk_manager):
        """Test that check updates current capital"""
        risk_manager.check_pre_trade(capital=9000, position_size=0.05)
        
        assert risk_manager.current_capital == 9000


class TestPositionSizing:
    """Test position size calculations"""
    
    def test_calculate_position_size_normal(self, risk_manager):
        """Test position size with normal volatility"""
        position_size = risk_manager.calculate_position_size(
            capital=10000,
            volatility=0.005,
            max_risk_pct=0.02
        )
        
        assert position_size > 0
        assert position_size <= risk_manager.max_position_size_pct
    
    def test_calculate_position_size_zero_volatility(self, risk_manager):
        """Test position size with zero volatility"""
        position_size = risk_manager.calculate_position_size(
            capital=10000,
            volatility=0,
            max_risk_pct=0.02
        )
        
        # Should return max position size
        assert position_size == risk_manager.max_position_size_pct
    
    def test_calculate_position_size_negative_volatility(self, risk_manager):
        """Test position size with negative volatility (invalid)"""
        position_size = risk_manager.calculate_position_size(
            capital=10000,
            volatility=-0.001,
            max_risk_pct=0.02
        )
        
        # Should return max position size
        assert position_size == risk_manager.max_position_size_pct
    
    def test_calculate_position_size_high_volatility(self, risk_manager):
        """Test position size reduced in high volatility"""
        # Use higher risk percentage so cap isn't hit
        size_low_vol = risk_manager.calculate_position_size(
            capital=10000,
            volatility=0.001,
            max_risk_pct=0.20  # 20% risk allows for differentiation
        )
        
        size_high_vol = risk_manager.calculate_position_size(
            capital=10000,
            volatility=0.01,
            max_risk_pct=0.20
        )
        
        # High volatility should result in smaller position
        # size_low_vol = min(0.20/0.001, 0.10) = 0.10 (capped)
        # size_high_vol = min(0.20/0.01, 0.10) = 0.10 (capped)
        # Both are capped, so they're equal
        
        # Test that volatility adjustment works when not capped
        # Use smaller max_risk_pct so calculations differ
        size_low_vol2 = risk_manager.calculate_position_size(
            capital=10000,
            volatility=0.1,  # Very high vol
            max_risk_pct=0.02
        )
        
        size_high_vol2 = risk_manager.calculate_position_size(
            capital=10000,
            volatility=0.5,  # Even higher vol
            max_risk_pct=0.02
        )
        
        # 0.02/0.1 = 0.2, capped to 0.10
        # 0.02/0.5 = 0.04, not capped
        assert size_high_vol2 < size_low_vol2
    
    def test_position_size_capped_at_max(self, risk_manager):
        """Test position size is capped at maximum"""
        position_size = risk_manager.calculate_position_size(
            capital=10000,
            volatility=0.0001,  # Very low volatility
            max_risk_pct=0.5    # Very high risk
        )
        
        assert position_size <= risk_manager.max_position_size_pct


class TestTradeRecording:
    """Test trade recording and metric updates"""
    
    def test_record_winning_trade(self, risk_manager):
        """Test recording a profitable trade"""
        initial_capital = risk_manager.current_capital
        
        risk_manager.record_trade(pnl=100)
        
        assert risk_manager.current_capital == initial_capital + 100
        assert risk_manager.daily_pnl == 100
        assert risk_manager.weekly_pnl == 100
    
    def test_record_losing_trade(self, risk_manager):
        """Test recording a losing trade"""
        initial_capital = risk_manager.current_capital
        
        risk_manager.record_trade(pnl=-50)
        
        assert risk_manager.current_capital == initial_capital - 50
        assert risk_manager.daily_pnl == -50
        assert risk_manager.weekly_pnl == -50
    
    def test_record_multiple_trades(self, risk_manager):
        """Test recording multiple trades"""
        risk_manager.record_trade(pnl=100)
        risk_manager.record_trade(pnl=-30)
        risk_manager.record_trade(pnl=50)
        
        assert risk_manager.current_capital == 10120
        assert risk_manager.daily_pnl == 120
        assert risk_manager.weekly_pnl == 120
    
    def test_peak_capital_updated_on_profit(self, risk_manager):
        """Test peak capital updates when new high"""
        assert risk_manager.peak_capital == 10000
        
        risk_manager.record_trade(pnl=500)
        
        assert risk_manager.peak_capital == 10500
    
    def test_peak_capital_not_updated_on_loss(self, risk_manager):
        """Test peak capital not updated on loss"""
        risk_manager.record_trade(pnl=500)
        assert risk_manager.peak_capital == 10500
        
        risk_manager.record_trade(pnl=-200)
        
        assert risk_manager.peak_capital == 10500  # Still 10500


class TestResetFunctionality:
    """Test reset functionality"""
    
    def test_reset_daily(self, risk_manager):
        """Test daily reset clears daily P&L"""
        risk_manager.daily_pnl = 100
        risk_manager.weekly_pnl = 200
        
        risk_manager.reset_daily()
        
        assert risk_manager.daily_pnl == 0
        assert risk_manager.weekly_pnl == 200  # Weekly not reset on non-Monday
    
    @patch('src.risk.risk_manager.datetime')
    def test_reset_weekly_on_monday(self, mock_datetime, risk_manager):
        """Test weekly reset on Monday"""
        # Mock Monday
        mock_datetime.now.return_value.date.return_value = datetime(2025, 1, 6).date()  # Monday
        
        risk_manager.daily_pnl = 100
        risk_manager.weekly_pnl = 500
        
        risk_manager.reset_daily()
        
        assert risk_manager.daily_pnl == 0
        assert risk_manager.weekly_pnl == 0  # Weekly reset on Monday
    
    @patch('src.risk.risk_manager.datetime')
    def test_no_weekly_reset_on_tuesday(self, mock_datetime, risk_manager):
        """Test no weekly reset on Tuesday"""
        # Mock Tuesday
        mock_datetime.now.return_value.date.return_value = datetime(2025, 1, 7).date()  # Tuesday
        
        risk_manager.weekly_pnl = 500
        
        risk_manager.reset_daily()
        
        assert risk_manager.weekly_pnl == 500  # Not reset


class TestMetrics:
    """Test metric calculations"""
    
    def test_get_drawdown(self, risk_manager):
        """Test drawdown calculation"""
        risk_manager.peak_capital = 12000
        risk_manager.current_capital = 10000
        
        drawdown = risk_manager.get_drawdown()
        
        assert abs(drawdown - 0.1667) < 0.001  # (12000-10000)/12000
    
    def test_get_drawdown_at_peak(self, risk_manager):
        """Test drawdown is zero at peak"""
        risk_manager.current_capital = risk_manager.peak_capital
        
        drawdown = risk_manager.get_drawdown()
        
        assert drawdown == 0.0
    
    def test_get_daily_loss(self, risk_manager):
        """Test daily loss percentage"""
        risk_manager.daily_pnl = -200
        risk_manager.current_capital = 10000
        
        daily_loss = risk_manager.get_daily_loss()
        
        assert daily_loss == -0.02  # -200/10000
    
    def test_get_metrics(self, risk_manager):
        """Test get_metrics returns all metrics"""
        risk_manager.record_trade(pnl=100)
        risk_manager.record_trade(pnl=-50)
        
        metrics = risk_manager.get_metrics()
        
        assert 'current_capital' in metrics
        assert 'peak_capital' in metrics
        assert 'daily_pnl' in metrics
        assert 'weekly_pnl' in metrics
        assert 'drawdown' in metrics
        assert 'daily_loss_pct' in metrics
        assert metrics['current_capital'] == 10050


class TestUpdateMetrics:
    """Test update_metrics with positions"""
    
    def test_update_metrics_with_unrealized_profit(self, risk_manager):
        """Test update metrics with unrealized profit"""
        positions = [
            {'unrealized_pnl': 100},
            {'unrealized_pnl': 50}
        ]
        
        risk_manager.update_metrics(positions)
        
        assert risk_manager.peak_capital == 10150
    
    def test_update_metrics_with_unrealized_loss(self, risk_manager):
        """Test update metrics with unrealized loss"""
        risk_manager.peak_capital = 10500
        
        positions = [
            {'unrealized_pnl': -100},
            {'unrealized_pnl': -50}
        ]
        
        risk_manager.update_metrics(positions)
        
        # Peak should not decrease
        assert risk_manager.peak_capital == 10500
    
    def test_update_metrics_empty_positions(self, risk_manager):
        """Test update metrics with no positions"""
        risk_manager.update_metrics([])
        
        assert risk_manager.peak_capital == 10000


class TestEdgeCases:
    """Test edge cases"""
    
    def test_zero_capital(self):
        """Test with zero initial capital"""
        rm = RiskManager(initial_capital=0)
        
        assert rm.current_capital == 0
        assert rm.peak_capital == 0
    
    def test_get_drawdown_zero_capital(self):
        """Test drawdown with zero capital"""
        rm = RiskManager(initial_capital=0)
        
        drawdown = rm.get_drawdown()
        
        assert drawdown == 0.0
    
    def test_get_daily_loss_zero_capital(self):
        """Test daily loss with zero capital"""
        rm = RiskManager(initial_capital=0)
        
        daily_loss = rm.get_daily_loss()
        
        assert daily_loss == 0.0
    
    def test_large_pnl(self, risk_manager):
        """Test with very large P&L"""
        risk_manager.record_trade(pnl=1000000)
        
        assert risk_manager.current_capital == 1010000
        assert risk_manager.peak_capital == 1010000
    
    def test_negative_capital(self, risk_manager):
        """Test handling negative capital (blown account)"""
        risk_manager.record_trade(pnl=-15000)  # Loss larger than capital
        
        assert risk_manager.current_capital == -5000
    
    def test_very_small_position_size(self, risk_manager):
        """Test with very small position size"""
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.0001)
        
        assert result['allowed'] is True
    
    def test_zero_position_size(self, risk_manager):
        """Test with zero position size"""
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.0)
        
        assert result['allowed'] is True
    
    def test_at_daily_loss_boundary(self, risk_manager):
        """Test exactly at daily loss limit"""
        # Set daily loss to exactly -3%
        risk_manager.daily_pnl = -300  # -3% of 10000
        
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.05)
        
        # Should be allowed (not exceeded)
        assert result['allowed'] is True
    
    def test_just_over_daily_loss_boundary(self, risk_manager):
        """Test just over daily loss limit"""
        # Set daily loss to -3.01%
        risk_manager.daily_pnl = -301
        
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.05)
        
        assert result['allowed'] is False
    
    def test_extreme_drawdown(self, risk_manager):
        """Test extreme drawdown scenario"""
        risk_manager.peak_capital = 100000
        risk_manager.current_capital = 10000  # 90% drawdown
        
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.05)
        
        assert result['allowed'] is False
        assert result['metric'] == 'drawdown'


class TestConcurrentConditions:
    """Test when multiple risk limits are at play"""
    
    def test_daily_loss_checked_first(self, risk_manager):
        """Test daily loss is checked before weekly loss"""
        # Set both limits
        risk_manager.daily_pnl = -350  # Over daily limit
        risk_manager.weekly_pnl = -400  # Over weekly limit too
        
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.05)
        
        # Daily loss should be reported first
        assert result['metric'] == 'daily_loss'
    
    def test_position_size_checked_last(self, risk_manager):
        """Test position size is checked last"""
        # Set position size too high but other limits OK
        result = risk_manager.check_pre_trade(capital=10000, position_size=0.20)
        
        # Position size should be the rejection reason
        assert result['metric'] == 'position_size'


class TestTradeHistory:
    """Test trade history tracking for Kelly calculation"""
    
    def test_trade_history_empty(self):
        """Test empty trade history"""
        from src.risk.risk_manager import TradeHistory
        history = TradeHistory()
        
        assert history.total_trades == 0
        assert history.win_rate == 0.5  # Neutral prior
        assert history.avg_win == 0.0
        assert history.avg_loss == 0.0
        assert history.win_loss_ratio == 1.0
    
    def test_add_winning_trade(self):
        """Test adding winning trades"""
        from src.risk.risk_manager import TradeHistory
        history = TradeHistory()
        
        history.add_trade(100)
        
        assert history.total_trades == 1
        assert history.wins == 1
        assert history.losses == 0
        assert history.win_rate == 1.0
        assert history.avg_win == 100.0
    
    def test_add_losing_trade(self):
        """Test adding losing trades"""
        from src.risk.risk_manager import TradeHistory
        history = TradeHistory()
        
        history.add_trade(-50)
        
        assert history.total_trades == 1
        assert history.wins == 0
        assert history.losses == 1
        assert history.win_rate == 0.0
        assert history.avg_loss == 50.0
    
    def test_win_loss_ratio(self):
        """Test win/loss ratio calculation"""
        from src.risk.risk_manager import TradeHistory
        history = TradeHistory()
        
        history.add_trade(200)  # Win
        history.add_trade(-50)  # Loss
        
        assert history.win_rate == 0.5
        assert history.avg_win == 200.0
        assert history.avg_loss == 50.0
        assert history.win_loss_ratio == 4.0  # 200/50
    
    def test_consecutive_losses(self):
        """Test consecutive loss tracking"""
        from src.risk.risk_manager import TradeHistory
        history = TradeHistory()
        
        history.add_trade(-50)
        history.add_trade(-30)
        history.add_trade(-20)
        
        assert history.consecutive_losses == 3
        assert history.max_consecutive_losses == 3
    
    def test_consecutive_losses_reset_on_win(self):
        """Test consecutive losses reset on win"""
        from src.risk.risk_manager import TradeHistory
        history = TradeHistory()
        
        history.add_trade(-50)
        history.add_trade(-30)
        history.add_trade(100)  # Win
        
        assert history.consecutive_losses == 0
        assert history.max_consecutive_losses == 2
    
    def test_profit_factor(self):
        """Test profit factor calculation"""
        from src.risk.risk_manager import TradeHistory
        history = TradeHistory()
        
        history.add_trade(300)  # Win
        history.add_trade(200)  # Win
        history.add_trade(-100) # Loss
        
        # Total wins = 500, Total losses = 100
        assert history.profit_factor == 5.0


class TestKellyCriterion:
    """Test Kelly Criterion calculations"""
    
    def test_kelly_with_positive_edge(self, risk_manager):
        """Test Kelly calculation with positive edge"""
        # Simulate trades: 60% win rate, avg win = 2x avg loss
        for _ in range(6):
            risk_manager.record_trade(200)  # Wins
        for _ in range(4):
            risk_manager.record_trade(-100)  # Losses
        
        kelly_fraction, raw_kelly, has_edge = risk_manager.calculate_kelly_position_size()
        
        # Win rate = 0.6, W/L ratio = 2.0
        # Kelly = (0.6 * 2.0 - 0.4) / 2.0 = (1.2 - 0.4) / 2.0 = 0.4
        # Half-Kelly = 0.2
        assert has_edge is True
        assert abs(raw_kelly - 0.4) < 0.01
        assert abs(kelly_fraction - 0.2) < 0.01  # Half of 0.4
    
    def test_kelly_with_negative_edge(self, risk_manager):
        """Test Kelly calculation with negative edge"""
        # Simulate trades: 40% win rate, avg win = avg loss
        for _ in range(4):
            risk_manager.record_trade(100)  # Wins
        for _ in range(6):
            risk_manager.record_trade(-100)  # Losses
        
        kelly_fraction, raw_kelly, has_edge = risk_manager.calculate_kelly_position_size()
        
        # Win rate = 0.4, W/L ratio = 1.0
        # Kelly = (0.4 * 1.0 - 0.6) / 1.0 = -0.2
        assert has_edge is False
        assert raw_kelly < 0
        assert kelly_fraction == 0.0  # Should floor at 0
    
    def test_kelly_fraction_parameter(self):
        """Test custom Kelly fraction parameter"""
        from src.risk.risk_manager import RiskManager
        
        # Quarter Kelly
        rm = RiskManager(kelly_fraction=0.25)
        
        # Add trades with known stats
        for _ in range(6):
            rm.record_trade(200)
        for _ in range(4):
            rm.record_trade(-100)
        
        kelly_fraction, raw_kelly, _ = rm.calculate_kelly_position_size()
        
        # Quarter Kelly = 0.4 * 0.25 = 0.1
        assert abs(kelly_fraction - 0.1) < 0.01


class TestCompounding:
    """Test continuous compounding logic"""
    
    def test_compounding_multiplier_initial(self, risk_manager):
        """Test compounding multiplier at initial capital"""
        multiplier = risk_manager.calculate_compounding_multiplier()
        
        assert multiplier == 1.0  # No compounding at start
    
    def test_compounding_multiplier_after_profit(self, risk_manager):
        """Test compounding multiplier increases with profit"""
        risk_manager.current_capital = 12000  # 20% gain
        
        multiplier = risk_manager.calculate_compounding_multiplier()
        
        assert abs(multiplier - 1.2) < 0.01
    
    def test_compounding_multiplier_after_loss(self, risk_manager):
        """Test compounding multiplier decreases with loss"""
        risk_manager.current_capital = 8000  # 20% loss
        
        multiplier = risk_manager.calculate_compounding_multiplier()
        
        assert abs(multiplier - 0.8) < 0.01
    
    def test_compounding_multiplier_floor(self, risk_manager):
        """Test compounding multiplier has floor"""
        risk_manager.current_capital = 500  # 95% loss
        
        multiplier = risk_manager.calculate_compounding_multiplier()
        
        assert multiplier >= 0.1  # Should be floored
    
    def test_compounding_multiplier_cap(self, risk_manager):
        """Test compounding multiplier has cap"""
        risk_manager.current_capital = 35000  # 250% gain
        
        multiplier = risk_manager.calculate_compounding_multiplier()
        
        assert multiplier <= 3.0  # Should be capped
    
    def test_100_percent_growth_target(self, risk_manager):
        """Test achieving 100% growth target"""
        # Simulate growth from 10000 to 20000
        for _ in range(10):
            risk_manager.record_trade(1000)
        
        assert risk_manager.current_capital == 20000
        
        multiplier = risk_manager.calculate_compounding_multiplier()
        assert abs(multiplier - 2.0) < 0.01  # 2x position size


class TestCircuitBreaker:
    """Test circuit breaker functionality"""
    
    def test_circuit_breaker_not_active_initially(self, risk_manager):
        """Test circuit breaker starts inactive"""
        assert risk_manager.circuit_breaker_active is False
    
    def test_circuit_breaker_activates_after_losses(self, risk_manager):
        """Test circuit breaker activates after consecutive losses"""
        risk_manager.record_trade(-50)
        risk_manager.record_trade(-50)
        
        assert risk_manager.circuit_breaker_active is True
    
    def test_circuit_breaker_deactivates_on_win(self, risk_manager):
        """Test circuit breaker deactivates on win"""
        risk_manager.record_trade(-50)
        risk_manager.record_trade(-50)
        assert risk_manager.circuit_breaker_active is True
        
        risk_manager.record_trade(100)
        assert risk_manager.circuit_breaker_active is False
    
    def test_circuit_breaker_reduces_position_size(self, risk_manager):
        """Test circuit breaker reduces position size"""
        # Activate circuit breaker
        risk_manager.record_trade(-50)
        risk_manager.record_trade(-50)
        
        # Calculate position size
        position_size = risk_manager.calculate_position_size(
            capital=10000,
            volatility=0.005,
            max_risk_pct=0.02
        )
        
        # Calculate without circuit breaker
        risk_manager.circuit_breaker_active = False
        position_size_normal = risk_manager.calculate_position_size(
            capital=10000,
            volatility=0.005,
            max_risk_pct=0.02
        )
        
        assert position_size < position_size_normal


class TestMetricsWithKelly:
    """Test metrics include Kelly statistics"""
    
    def test_get_metrics_includes_trade_stats(self, risk_manager):
        """Test metrics include trade history stats"""
        risk_manager.record_trade(100)
        risk_manager.record_trade(-50)
        
        metrics = risk_manager.get_metrics()
        
        assert 'total_trades' in metrics
        assert 'wins' in metrics
        assert 'losses' in metrics
        assert 'win_rate' in metrics
        assert metrics['total_trades'] == 2
    
    def test_get_metrics_includes_kelly_after_min_trades(self, risk_manager):
        """Test metrics include Kelly stats after minimum trades"""
        # Add enough trades to trigger Kelly calculation
        for i in range(20):
            risk_manager.record_trade(100 if i % 2 == 0 else -50)
        
        metrics = risk_manager.get_metrics()
        
        assert 'kelly_position_pct' in metrics
        assert 'kelly_raw' in metrics
        assert 'kelly_edge' in metrics
    
    def test_get_metrics_includes_compounding(self, risk_manager):
        """Test metrics include compounding multiplier"""
        risk_manager.record_trade(1000)
        
        metrics = risk_manager.get_metrics()
        
        assert 'capital_multiplier' in metrics
        assert abs(metrics['capital_multiplier'] - 1.1) < 0.01


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

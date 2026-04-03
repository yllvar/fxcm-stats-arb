"""
Performance Metrics Module

Comprehensive metrics for backtest evaluation including:
- Risk-adjusted returns
- Drawdown analysis
- Trade analysis
- Statistical tests
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from scipy import stats
import logging

logger = logging.getLogger(__name__)


class PerformanceMetrics:
    """
    Comprehensive performance metrics calculator
    """
    
    @staticmethod
    def calculate_all(equity_curve: List[float], 
                     trades: List,
                     risk_free_rate: float = 0.0) -> Dict:
        """
        Calculate all performance metrics
        
        Args:
            equity_curve: List of equity values
            trades: List of trade objects
            risk_free_rate: Annual risk-free rate
            
        Returns:
            Dictionary of all metrics
        """
        
        metrics = {}
        
        # Returns
        returns = np.diff(equity_curve) / equity_curve[:-1]
        
        # Basic metrics
        metrics['total_return'] = (equity_curve[-1] / equity_curve[0] - 1) * 100
        metrics['annualized_return'] = PerformanceMetrics._annualized_return(equity_curve)
        metrics['cagr'] = PerformanceMetrics._cagr(equity_curve)
        
        # Risk metrics
        metrics['volatility'] = np.std(returns) * np.sqrt(252) * 100
        metrics['downside_volatility'] = PerformanceMetrics._downside_volatility(returns)
        metrics['max_drawdown'] = PerformanceMetrics._max_drawdown(equity_curve)
        metrics['max_drawdown_pct'] = PerformanceMetrics._max_drawdown_pct(equity_curve)
        metrics['avg_drawdown'] = PerformanceMetrics._avg_drawdown(equity_curve)
        metrics['drawdown_duration'] = PerformanceMetrics._drawdown_duration(equity_curve)
        
        # Risk-adjusted returns
        metrics['sharpe_ratio'] = PerformanceMetrics._sharpe_ratio(returns, risk_free_rate)
        metrics['sortino_ratio'] = PerformanceMetrics._sortino_ratio(returns, risk_free_rate)
        metrics['calmar_ratio'] = PerformanceMetrics._calmar_ratio(equity_curve)
        metrics['omega_ratio'] = PerformanceMetrics._omega_ratio(returns)
        metrics['information_ratio'] = PerformanceMetrics._information_ratio(returns)
        
        # Trade metrics
        if trades:
            metrics.update(PerformanceMetrics._trade_metrics(trades))
        
        # Statistical tests
        metrics['t_stat'] = PerformanceMetrics._t_stat(returns)
        metrics['p_value'] = PerformanceMetrics._p_value(returns)
        metrics['skewness'] = stats.skew(returns)
        metrics['kurtosis'] = stats.kurtosis(returns)
        
        # VaR and CVaR
        metrics['var_95'] = PerformanceMetrics._var(returns, 0.95)
        metrics['cvar_95'] = PerformanceMetrics._cvar(returns, 0.95)
        
        return metrics
    
    @staticmethod
    def _annualized_return(equity_curve: List[float], periods_per_year: int = 252) -> float:
        """Calculate annualized return"""
        if len(equity_curve) < 2:
            return 0.0
        total_return = equity_curve[-1] / equity_curve[0] - 1
        n_periods = len(equity_curve) - 1
        return ((1 + total_return) ** (periods_per_year / n_periods) - 1) * 100
    
    @staticmethod
    def _cagr(equity_curve: List[float]) -> float:
        """Calculate CAGR (Compound Annual Growth Rate)"""
        if len(equity_curve) < 2:
            return 0.0
        total_return = equity_curve[-1] / equity_curve[0] - 1
        n_years = len(equity_curve) / (252 * 24)  # Hourly data
        return ((1 + total_return) ** (1 / n_years) - 1) * 100 if n_years > 0 else 0
    
    @staticmethod
    def _max_drawdown(equity_curve: List[float]) -> float:
        """Calculate maximum drawdown in dollars"""
        if len(equity_curve) < 2:
            return 0.0
        peak = np.maximum.accumulate(equity_curve)
        drawdown = peak - equity_curve
        return np.max(drawdown)
    
    @staticmethod
    def _max_drawdown_pct(equity_curve: List[float]) -> float:
        """Calculate maximum drawdown as percentage"""
        if len(equity_curve) < 2:
            return 0.0
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak
        return np.max(drawdown) * 100
    
    @staticmethod
    def _avg_drawdown(equity_curve: List[float]) -> float:
        """Calculate average drawdown"""
        if len(equity_curve) < 2:
            return 0.0
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak
        return np.mean(drawdown[drawdown > 0]) * 100 if np.any(drawdown > 0) else 0
    
    @staticmethod
    def _drawdown_duration(equity_curve: List[float]) -> Dict:
        """Calculate drawdown duration statistics"""
        if len(equity_curve) < 2:
            return {'max': 0, 'avg': 0}
        
        peak = np.maximum.accumulate(equity_curve)
        in_drawdown = equity_curve < peak
        
        durations = []
        current_duration = 0
        
        for dd in in_drawdown:
            if dd:
                current_duration += 1
            elif current_duration > 0:
                durations.append(current_duration)
                current_duration = 0
        
        if current_duration > 0:
            durations.append(current_duration)
        
        return {
            'max': max(durations) if durations else 0,
            'avg': np.mean(durations) if durations else 0,
            'count': len(durations)
        }
    
    @staticmethod
    def _sharpe_ratio(returns: np.ndarray, risk_free_rate: float = 0.0) -> float:
        """Calculate Sharpe ratio"""
        if len(returns) < 2 or np.std(returns) == 0:
            return 0.0
        excess_returns = returns - risk_free_rate / (252 * 24)  # Hourly
        return np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252 * 24)
    
    @staticmethod
    def _downside_volatility(returns: np.ndarray) -> float:
        """Calculate downside volatility"""
        if len(returns) < 2:
            return 0.0
        downside = returns[returns < 0]
        return np.std(downside) * np.sqrt(252) * 100 if len(downside) > 0 else 0.0
    
    @staticmethod
    def _sortino_ratio(returns: np.ndarray, risk_free_rate: float = 0.0) -> float:
        """Calculate Sortino ratio"""
        if len(returns) < 2:
            return 0.0
        excess_returns = returns - risk_free_rate / (252 * 24)
        downside = excess_returns[excess_returns < 0]
        if len(downside) == 0 or np.std(downside) == 0:
            return 0.0
        return np.mean(excess_returns) / np.std(downside) * np.sqrt(252 * 24)
    
    @staticmethod
    def _calmar_ratio(equity_curve: List[float]) -> float:
        """Calculate Calmar ratio"""
        if len(equity_curve) < 2:
            return 0.0
        annual_return = PerformanceMetrics._annualized_return(equity_curve) / 100
        max_dd = PerformanceMetrics._max_drawdown_pct(equity_curve) / 100
        return annual_return / max_dd if max_dd > 0 else 0
    
    @staticmethod
    def _omega_ratio(returns: np.ndarray, threshold: float = 0.0) -> float:
        """Calculate Omega ratio"""
        if len(returns) == 0:
            return 0.0
        gains = returns[returns > threshold] - threshold
        losses = threshold - returns[returns < threshold]
        return np.sum(gains) / np.sum(losses) if np.sum(losses) > 0 else float('inf')
    
    @staticmethod
    def _information_ratio(returns: np.ndarray, benchmark_returns: np.ndarray = None) -> float:
        """Calculate information ratio"""
        if benchmark_returns is None:
            # Use zero as benchmark
            benchmark_returns = np.zeros_like(returns)
        if len(returns) < 2:
            return 0.0
        active_returns = returns - benchmark_returns
        tracking_error = np.std(active_returns)
        return np.mean(active_returns) / tracking_error if tracking_error > 0 else 0
    
    @staticmethod
    def _trade_metrics(trades: List) -> Dict:
        """Calculate trade-level metrics"""
        
        if not trades:
            return {}
        
        # Separate wins and losses
        wins = [t for t in trades if hasattr(t, 'is_winner') and t.is_winner]
        losses = [t for t in trades if hasattr(t, 'is_winner') and not t.is_winner]
        
        # Basic counts
        total_trades = len(trades)
        winning_trades = len(wins)
        losing_trades = len(losses)
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # P&L metrics
        gross_profit = sum(t.pnl_total for t in wins) if wins else 0
        gross_loss = abs(sum(t.pnl_total for t in losses)) if losses else 0
        net_profit = gross_profit - gross_loss
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Trade size metrics
        avg_win = np.mean([t.pnl_total for t in wins]) if wins else 0
        avg_loss = np.mean([t.pnl_total for t in losses]) if losses else 0
        largest_win = max([t.pnl_total for t in wins], default=0)
        largest_loss = min([t.pnl_total for t in losses], default=0)
        
        # Risk-reward ratio
        avg_risk_reward = abs(avg_win / avg_loss) if avg_loss != 0 else float('inf')
        
        # Consecutive wins/losses
        consecutive_wins = PerformanceMetrics._max_consecutive([t.is_winner for t in trades], True)
        consecutive_losses = PerformanceMetrics._max_consecutive([t.is_winner for t in trades], False)
        
        # Holding period
        if hasattr(trades[0], 'holding_period_hours'):
            avg_holding = np.mean([t.holding_period_hours for t in trades])
        else:
            avg_holding = 0
        
        return {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate * 100,
            'gross_profit': gross_profit,
            'gross_loss': gross_loss,
            'net_profit': net_profit,
            'profit_factor': profit_factor,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'largest_win': largest_win,
            'largest_loss': largest_loss,
            'avg_risk_reward': avg_risk_reward,
            'consecutive_wins': consecutive_wins,
            'consecutive_losses': consecutive_losses,
            'avg_holding_period': avg_holding
        }
    
    @staticmethod
    def _max_consecutive(values: List[bool], target: bool) -> int:
        """Calculate maximum consecutive occurrences"""
        max_count = 0
        current_count = 0
        
        for v in values:
            if v == target:
                current_count += 1
                max_count = max(max_count, current_count)
            else:
                current_count = 0
        
        return max_count
    
    @staticmethod
    def _t_stat(returns: np.ndarray) -> float:
        """Calculate t-statistic for mean return"""
        if len(returns) < 2:
            return 0.0
        return stats.ttest_1samp(returns, 0)[0]
    
    @staticmethod
    def _p_value(returns: np.ndarray) -> float:
        """Calculate p-value for mean return"""
        if len(returns) < 2:
            return 1.0
        return stats.ttest_1samp(returns, 0)[1]
    
    @staticmethod
    def _var(returns: np.ndarray, confidence: float = 0.95) -> float:
        """Calculate Value at Risk"""
        if len(returns) == 0:
            return 0.0
        return np.percentile(returns, (1 - confidence) * 100)
    
    @staticmethod
    def _cvar(returns: np.ndarray, confidence: float = 0.95) -> float:
        """Calculate Conditional Value at Risk (Expected Shortfall)"""
        if len(returns) == 0:
            return 0.0
        var = PerformanceMetrics._var(returns, confidence)
        return np.mean(returns[returns <= var])
    
    @staticmethod
    def generate_report(metrics: Dict) -> str:
        """Generate formatted metrics report"""
        
        report = f"""
{'='*60}
PERFORMANCE METRICS REPORT
{'='*60}

📈 RETURNS
{'-'*60}
  Total Return:          {metrics.get('total_return', 0):>10.2f}%
  Annualized Return:     {metrics.get('annualized_return', 0):>10.2f}%
  CAGR:                  {metrics.get('cagr', 0):>10.2f}%

⚠️ RISK
{'-'*60}
  Volatility:            {metrics.get('volatility', 0):>10.2f}%
  Max Drawdown:          {metrics.get('max_drawdown_pct', 0):>10.2f}%
  Avg Drawdown:          {metrics.get('avg_drawdown', 0):>10.2f}%
  VaR (95%):             {metrics.get('var_95', 0):>10.4f}
  CVaR (95%):            {metrics.get('cvar_95', 0):>10.4f}

📊 RISK-ADJUSTED RETURNS
{'-'*60}
  Sharpe Ratio:          {metrics.get('sharpe_ratio', 0):>10.2f}
  Sortino Ratio:         {metrics.get('sortino_ratio', 0):>10.2f}
  Calmar Ratio:          {metrics.get('calmar_ratio', 0):>10.2f}
  Omega Ratio:           {metrics.get('omega_ratio', 0):>10.2f}

🔄 TRADE STATISTICS
{'-'*60}
  Total Trades:          {metrics.get('total_trades', 0):>10}
  Winning Trades:        {metrics.get('winning_trades', 0):>10}
  Losing Trades:         {metrics.get('losing_trades', 0):>10}
  Win Rate:              {metrics.get('win_rate', 0):>10.1f}%
  Profit Factor:         {metrics.get('profit_factor', 0):>10.2f}

💰 TRADE P&L
{'-'*60}
  Gross Profit:          ${metrics.get('gross_profit', 0):>9.2f}
  Gross Loss:            ${metrics.get('gross_loss', 0):>9.2f}
  Net Profit:            ${metrics.get('net_profit', 0):>9.2f}
  Avg Win:               ${metrics.get('avg_win', 0):>9.2f}
  Avg Loss:              ${metrics.get('avg_loss', 0):>9.2f}
  Avg Risk/Reward:       {metrics.get('avg_risk_reward', 0):>10.2f}

📈 STATISTICAL TESTS
{'-'*60}
  T-Statistic:           {metrics.get('t_stat', 0):>10.2f}
  P-Value:               {metrics.get('p_value', 0):>10.4f}
  Skewness:              {metrics.get('skewness', 0):>10.2f}
  Kurtosis:              {metrics.get('kurtosis', 0):>10.2f}

{'='*60}
"""
        
        return report
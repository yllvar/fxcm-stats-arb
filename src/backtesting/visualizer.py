"""
Visualization Module

Creates charts and visualizations for backtest results:
- Equity curve
- Drawdown chart
- Trade distribution
- Parameter stability
- Walk-forward performance
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
plt.rcParams['figure.figsize'] = (12, 8)
plt.rcParams['font.size'] = 10


class BacktestVisualizer:
    """
    Visualization class for backtest results
    """
    
    def __init__(self, output_dir: str = './results'):
        """
        Initialize visualizer
        
        Args:
            output_dir: Directory to save charts
        """
        self.output_dir = output_dir
        
        # Create output directory
        import os
        os.makedirs(output_dir, exist_ok=True)
    
    def plot_equity_curve(self, equity_curve: List[float], 
                          title: str = "Equity Curve",
                          save: bool = True) -> plt.Figure:
        """
        Plot equity curve
        
        Args:
            equity_curve: List of equity values
            title: Chart title
            save: Whether to save the chart
            
        Returns:
            Matplotlib figure
        """
        
        fig, ax = plt.subplots(figsize=(14, 6))
        
        # Plot equity curve
        ax.plot(equity_curve, linewidth=1.5, color='#2E86AB')
        
        # Add horizontal line at starting capital
        ax.axhline(y=equity_curve[0], color='gray', linestyle='--', alpha=0.5, label='Start')
        
        # Formatting
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xlabel('Period')
        ax.set_ylabel('Equity ($)')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Add min/max annotations
        max_idx = np.argmax(equity_curve)
        min_idx = np.argmin(equity_curve)
        ax.annotate(f'Max: ${equity_curve[max_idx]:.2f}', 
                   xy=(max_idx, equity_curve[max_idx]),
                   xytext=(10, 10), textcoords='offset points',
                   fontsize=9, color='green')
        ax.annotate(f'Min: ${equity_curve[min_idx]:.2f}', 
                   xy=(min_idx, equity_curve[min_idx]),
                   xytext=(10, -10), textcoords='offset points',
                   fontsize=9, color='red')
        
        plt.tight_layout()
        
        if save:
            filepath = f"{self.output_dir}/equity_curve.png"
            fig.savefig(filepath, dpi=150, bbox_inches='tight')
            logger.info(f"Saved equity curve to {filepath}")
        
        return fig
    
    def plot_drawdown(self, equity_curve: List[float],
                     title: str = "Drawdown",
                     save: bool = True) -> plt.Figure:
        """
        Plot drawdown chart
        
        Args:
            equity_curve: List of equity values
            title: Chart title
            save: Whether to save the chart
            
        Returns:
            Matplotlib figure
        """
        
        # Calculate drawdown
        peak = np.maximum.accumulate(equity_curve)
        drawdown = (peak - equity_curve) / peak * 100
        
        fig, ax = plt.subplots(figsize=(14, 4))
        
        # Plot drawdown
        ax.fill_between(range(len(drawdown)), 0, -drawdown, 
                        alpha=0.7, color='#E74C3C', label='Drawdown')
        ax.plot(-drawdown, linewidth=0.5, color='#C0392B')
        
        # Formatting
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xlabel('Period')
        ax.set_ylabel('Drawdown (%)')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # Add max drawdown annotation
        max_dd_idx = np.argmax(drawdown)
        ax.annotate(f'Max: {drawdown[max_dd_idx]:.2f}%', 
                   xy=(max_dd_idx, -drawdown[max_dd_idx]),
                   xytext=(10, -10), textcoords='offset points',
                   fontsize=9, color='darkred')
        
        plt.tight_layout()
        
        if save:
            filepath = f"{self.output_dir}/drawdown.png"
            fig.savefig(filepath, dpi=150, bbox_inches='tight')
            logger.info(f"Saved drawdown chart to {filepath}")
        
        return fig
    
    def plot_trade_distribution(self, trades: List,
                               title: str = "Trade P&L Distribution",
                               save: bool = True) -> plt.Figure:
        """
        Plot trade P&L distribution
        
        Args:
            trades: List of trade objects
            title: Chart title
            save: Whether to save the chart
            
        Returns:
            Matplotlib figure
        """
        
        if not trades:
            logger.warning("No trades to plot")
            return None
        
        # Extract P&L values
        pnl_values = [t.pnl_total for t in trades]
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        
        # Histogram
        ax1 = axes[0]
        colors = ['green' if p > 0 else 'red' for p in pnl_values]
        ax1.hist(pnl_values, bins=30, edgecolor='black', alpha=0.7, color='#3498DB')
        ax1.axvline(x=0, color='red', linestyle='--', alpha=0.5)
        ax1.set_title('P&L Distribution')
        ax1.set_xlabel('P&L ($)')
        ax1.set_ylabel('Frequency')
        ax1.grid(True, alpha=0.3)
        
        # Cumulative P&L
        ax2 = axes[1]
        cumulative_pnl = np.cumsum(pnl_values)
        ax2.plot(cumulative_pnl, linewidth=1.5, color='#2E86AB')
        ax2.axhline(y=0, color='gray', linestyle='--', alpha=0.5)
        ax2.fill_between(range(len(cumulative_pnl)), 0, cumulative_pnl, 
                        where=cumulative_pnl >= 0, alpha=0.3, color='green')
        ax2.fill_between(range(len(cumulative_pnl)), 0, cumulative_pnl, 
                        where=cumulative_pnl < 0, alpha=0.3, color='red')
        ax2.set_title('Cumulative P&L')
        ax2.set_xlabel('Trade #')
        ax2.set_ylabel('Cumulative P&L ($)')
        ax2.grid(True, alpha=0.3)
        
        plt.suptitle(title, fontsize=14, fontweight='bold')
        plt.tight_layout()
        
        if save:
            filepath = f"{self.output_dir}/trade_distribution.png"
            fig.savefig(filepath, dpi=150, bbox_inches='tight')
            logger.info(f"Saved trade distribution to {filepath}")
        
        return fig
    
    def plot_walk_forward_results(self, walk_forward_result,
                                 title: str = "Walk-Forward Analysis",
                                 save: bool = True) -> plt.Figure:
        """
        Plot walk-forward analysis results
        
        Args:
            walk_forward_result: WalkForwardResult object
            title: Chart title
            save: Whether to save the chart
            
        Returns:
            Matplotlib figure
        """
        
        if not walk_forward_result.windows:
            logger.warning("No walk-forward windows to plot")
            return None
        
        # Extract data
        window_ids = [w.window_id for w in walk_forward_result.windows]
        is_win_rates = [w.train_result.win_rate * 100 for w in walk_forward_result.windows]
        oos_win_rates = [w.test_result.win_rate * 100 for w in walk_forward_result.windows]
        is_profit_factors = [min(w.train_result.profit_factor, 5) for w in walk_forward_result.windows]
        oos_profit_factors = [min(w.test_result.profit_factor, 5) for w in walk_forward_result.windows]
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        # Win Rate Comparison
        ax1 = axes[0, 0]
        width = 0.35
        x = np.arange(len(window_ids))
        ax1.bar(x - width/2, is_win_rates, width, label='In-Sample', alpha=0.7, color='#3498DB')
        ax1.bar(x + width/2, oos_win_rates, width, label='Out-of-Sample', alpha=0.7, color='#E74C3C')
        ax1.axhline(y=50, color='gray', linestyle='--', alpha=0.5)
        ax1.set_xlabel('Window')
        ax1.set_ylabel('Win Rate (%)')
        ax1.set_title('Win Rate by Window')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Profit Factor Comparison
        ax2 = axes[0, 1]
        ax2.bar(x - width/2, is_profit_factors, width, label='In-Sample', alpha=0.7, color='#3498DB')
        ax2.bar(x + width/2, oos_profit_factors, width, label='Out-of-Sample', alpha=0.7, color='#E74C3C')
        ax2.axhline(y=1, color='gray', linestyle='--', alpha=0.5)
        ax2.set_xlabel('Window')
        ax2.set_ylabel('Profit Factor')
        ax2.set_title('Profit Factor by Window')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        # Equity Curves
        ax3 = axes[1, 0]
        for i, window in enumerate(walk_forward_result.windows[:5]):  # Show first 5 windows
            if window.test_result.equity_curve:
                ax3.plot(window.test_result.equity_curve, label=f'Window {i+1}', alpha=0.7)
        ax3.set_xlabel('Period')
        ax3.set_ylabel('Equity ($)')
        ax3.set_title('Out-of-Sample Equity Curves (First 5 Windows)')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # Parameter Stability
        ax4 = axes[1, 1]
        param_names = list(walk_forward_result.param_stability.keys())
        param_cvs = [walk_forward_result.param_stability[p]['cv'] for p in param_names]
        bars = ax4.barh(param_names, param_cvs, alpha=0.7, color='#9B59B6')
        ax4.set_xlabel('Coefficient of Variation')
        ax4.set_title('Parameter Stability (Lower = More Stable)')
        ax4.grid(True, alpha=0.3)
        
        # Add values to bars
        for bar, cv in zip(bars, param_cvs):
            ax4.text(bar.get_width() + 0.01, bar.get_y() + bar.get_height()/2,
                    f'{cv:.3f}', va='center', fontsize=9)
        
        plt.suptitle(title, fontsize=14, fontweight='bold')
        plt.tight_layout()
        
        if save:
            filepath = f"{self.output_dir}/walk_forward.png"
            fig.savefig(filepath, dpi=150, bbox_inches='tight')
            logger.info(f"Saved walk-forward chart to {filepath}")
        
        return fig
    
    def plot_monthly_returns(self, equity_curve: List[float],
                            timestamps: List[datetime] = None,
                            title: str = "Monthly Returns Heatmap",
                            save: bool = True) -> plt.Figure:
        """
        Plot monthly returns heatmap
        
        Args:
            equity_curve: List of equity values
            timestamps: List of timestamps (optional)
            title: Chart title
            save: Whether to save the chart
            
        Returns:
            Matplotlib figure
        """
        
        # Create a simple monthly return visualization
        # For hourly data, we'll aggregate by month
        
        if timestamps is None:
            timestamps = list(range(len(equity_curve)))
        
        # Create DataFrame
        df = pd.DataFrame({
            'timestamp': timestamps[:len(equity_curve)],
            'equity': equity_curve
        })
        
        if isinstance(df['timestamp'].iloc[0], (int, float)):
            # Create artificial timestamps
            df['timestamp'] = pd.date_range(start='2020-01-01', periods=len(df), freq='H')
        
        df.set_index('timestamp', inplace=True)
        
        # Resample to monthly
        monthly_equity = df['equity'].resample('M').last()
        monthly_returns = monthly_equity.pct_change() * 100
        
        # Create heatmap data
        monthly_returns_df = pd.DataFrame({
            'Year': monthly_returns.index.year,
            'Month': monthly_returns.index.month,
            'Return': monthly_returns.values
        })
        
        pivot = monthly_returns_df.pivot_table(
            values='Return', 
            index='Year', 
            columns='Month', 
            aggfunc='mean'
        )
        
        # Plot
        fig, ax = plt.subplots(figsize=(12, 4))
        
        im = ax.imshow(pivot.values, cmap='RdYlGn', aspect='auto', vmin=-10, vmax=10)
        
        # Labels
        ax.set_xticks(range(12))
        ax.set_xticklabels(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                           'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])
        ax.set_yticks(range(len(pivot.index)))
        ax.set_yticklabels(pivot.index)
        
        # Add values
        for i in range(len(pivot.index)):
            for j in range(12):
                if not np.isnan(pivot.values[i, j]):
                    ax.text(j, i, f'{pivot.values[i, j]:.1f}%', 
                           ha='center', va='center', fontsize=8)
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        plt.colorbar(im, label='Return (%)')
        plt.tight_layout()
        
        if save:
            filepath = f"{self.output_dir}/monthly_returns.png"
            fig.savefig(filepath, dpi=150, bbox_inches='tight')
            logger.info(f"Saved monthly returns to {filepath}")
        
        return fig
    
    def generate_all_charts(self, backtest_result, walk_forward_result=None):
        """
        Generate all charts
        
        Args:
            backtest_result: BacktestResult object
            walk_forward_result: WalkForwardResult object (optional)
        """
        
        logger.info("Generating all charts...")
        
        # Equity curve
        if backtest_result.equity_curve:
            self.plot_equity_curve(backtest_result.equity_curve, 
                                  "Statistical Arbitrage - Equity Curve")
        
        # Drawdown
        if backtest_result.equity_curve:
            self.plot_drawdown(backtest_result.equity_curve,
                              "Statistical Arbitrage - Drawdown")
        
        # Trade distribution
        if backtest_result.trades:
            self.plot_trade_distribution(backtest_result.trades,
                                        "Statistical Arbitrage - Trade Distribution")
        
        # Walk-forward results
        if walk_forward_result:
            self.plot_walk_forward_results(walk_forward_result,
                                          "Statistical Arbitrage - Walk-Forward Analysis")
        
        logger.info(f"All charts saved to {self.output_dir}")
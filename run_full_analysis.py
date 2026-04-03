#!/usr/bin/env python3
"""
Full Statistical Arbitrage Analysis

This script runs a complete analysis including:
1. Basic backtest with optimized parameters
2. Walk-forward analysis for robustness
3. Performance metrics calculation
4. Visualization and reporting

Usage:
    python run_full_analysis.py [--mode basic|walkforward|both]
"""

import sys
import os
import argparse
import logging
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict
import json

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

from backtesting.engine import BacktestEngine, BacktestConfig, BacktestResult
from backtesting.walk_forward import WalkForwardAnalyzer, WalkForwardConfig, WalkForwardResult
from backtesting.metrics import PerformanceMetrics
from backtesting.visualizer import BacktestVisualizer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('results/analysis.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_data() -> tuple:
    """Load EUR/USD and GBP/USD data"""
    
    logger.info("Loading data...")
    
    # Load EUR/USD
    eurusd_path = 'data/EURUSD/ohlcv/EURUSD-H1-COMBINED.csv'
    eurusd = pd.read_csv(eurusd_path)
    eurusd['datetime'] = pd.to_datetime(eurusd['datetime'])
    eurusd = eurusd.set_index('datetime')
    
    # Load GBP/USD (synthetic)
    gbpusd_path = 'data/GBPUSD/ohlcv/GBPUSD-H1-COMBINED.csv'
    gbpusd = pd.read_csv(gbpusd_path)
    gbpusd['datetime'] = pd.to_datetime(gbpusd['datetime'])
    gbpusd = gbpusd.set_index('datetime')
    
    logger.info(f"Loaded {len(eurusd)} EUR/USD bars and {len(gbpusd)} GBP/USD bars")
    
    return eurusd, gbpusd


def run_basic_backtest(eurusd: pd.DataFrame, gbpusd: pd.DataFrame) -> BacktestResult:
    """Run basic backtest with optimized parameters"""
    
    logger.info("=" * 60)
    logger.info("RUNNING BASIC BACKTEST")
    logger.info("=" * 60)
    
    # Optimized configuration
    config = BacktestConfig(
        initial_capital=10000.0,
        position_size_pct=0.10,
        max_positions=2,
        spread_pips=1.5,
        commission_per_lot=7.0,
        slippage_pips=0.5,
        max_daily_loss_pct=0.03,
        max_drawdown_pct=0.10,
        stop_loss_zscore=3.0,
        lookback_period=15,
        entry_threshold=2.2,
        exit_threshold=0.4,
        min_correlation=0.65
    )
    
    # Run backtest
    engine = BacktestEngine(config)
    result = engine.run(eurusd, gbpusd)
    
    # Calculate metrics
    metrics = PerformanceMetrics.calculate_all(
        result.equity_curve,
        result.trades
    )
    
    # Print report
    print(PerformanceMetrics.generate_report(metrics))
    
    return result


def run_walk_forward(eurusd: pd.DataFrame, gbpusd: pd.DataFrame) -> WalkForwardResult:
    """Run walk-forward analysis"""
    
    logger.info("=" * 60)
    logger.info("RUNNING WALK-FORWARD ANALYSIS")
    logger.info("=" * 60)
    
    # Walk-forward configuration
    config = WalkForwardConfig(
        train_size=500,
        test_size=100,
        step_size=50,
        optimize_params=True,
        param_grid={
            'lookback_period': [10, 15, 20],
            'entry_threshold': [2.0, 2.2, 2.5],
            'exit_threshold': [0.3, 0.4, 0.5],
            'min_correlation': [0.6, 0.65, 0.7]
        },
        min_trades_per_window=5,
        min_win_rate=0.40,
        min_profit_factor=0.7
    )
    
    # Run analysis
    analyzer = WalkForwardAnalyzer(config)
    result = analyzer.run(eurusd, gbpusd)
    
    # Print summary
    print(f"\n{'='*60}")
    print("WALK-FORWARD ANALYSIS SUMMARY")
    print(f"{'='*60}")
    print(f"Total Windows:           {result.total_windows}")
    print(f"Profitable Windows:      {result.profitable_windows} ({result.profitable_windows_pct:.1f}%)")
    print(f"Avg IS Win Rate:         {result.avg_is_win_rate*100:.1f}%")
    print(f"Avg OOS Win Rate:        {result.avg_oos_win_rate*100:.1f}%")
    print(f"Win Rate Degradation:    {result.win_rate_degradation*100:.2f}%")
    print(f"Avg IS Profit Factor:    {result.avg_is_profit_factor:.2f}")
    print(f"Avg OOS Profit Factor:   {result.avg_oos_profit_factor:.2f}")
    print(f"PF Degradation:          {result.profit_factor_degradation:.2f}")
    print(f"\nParameter Stability:")
    for param, stats in result.param_stability.items():
        print(f"  {param}: mean={stats['mean']:.2f}, std={stats['std']:.2f}, cv={stats['cv']:.3f}")
    print(f"{'='*60}\n")
    
    return result


def save_results(basic_result: BacktestResult, 
                walk_forward_result: WalkForwardResult,
                metrics: Dict):
    """Save results to JSON"""
    
    os.makedirs('results', exist_ok=True)
    
    # Prepare results
    results = {
        'timestamp': datetime.now().isoformat(),
        'basic_backtest': {
            'total_trades': basic_result.total_trades,
            'win_rate': basic_result.win_rate,
            'net_profit': basic_result.net_profit,
            'profit_factor': basic_result.profit_factor,
            'sharpe_ratio': basic_result.sharpe_ratio,
            'max_drawdown_pct': basic_result.max_drawdown_pct,
            'metrics': metrics
        }
    }
    
    # Add walk-forward results if available
    if walk_forward_result:
        results['walk_forward'] = {
            'total_windows': walk_forward_result.total_windows,
            'profitable_windows': walk_forward_result.profitable_windows,
            'profitable_windows_pct': walk_forward_result.profitable_windows_pct,
            'avg_oos_win_rate': walk_forward_result.avg_oos_win_rate,
            'avg_oos_profit_factor': walk_forward_result.avg_oos_profit_factor,
            'param_stability': walk_forward_result.param_stability
        }
    
    # Save
    with open('results/backtest_results.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    logger.info("Results saved to results/backtest_results.json")


def main():
    """Main entry point"""
    
    parser = argparse.ArgumentParser(description='Statistical Arbitrage Analysis')
    parser.add_argument('--mode', choices=['basic', 'walkforward', 'both'], 
                       default='both', help='Analysis mode')
    args = parser.parse_args()
    
    print("\n" + "=" * 70)
    print("STATISTICAL ARBITRAGE - FULL ANALYSIS")
    print("EUR/USD vs GBP/USD")
    print("=" * 70 + "\n")
    
    # Create results directory
    os.makedirs('results', exist_ok=True)
    
    # Load data
    eurusd, gbpusd = load_data()
    
    # Initialize visualizer
    visualizer = BacktestVisualizer(output_dir='results')
    
    # Run analysis based on mode
    basic_result = None
    walk_forward_result = None
    metrics = {}
    
    if args.mode in ['basic', 'both']:
        basic_result = run_basic_backtest(eurusd, gbpusd)
        
        # Calculate metrics
        if basic_result.trades:
            metrics = PerformanceMetrics.calculate_all(
                basic_result.equity_curve,
                basic_result.trades
            )
    
    if args.mode in ['walkforward', 'both']:
        walk_forward_result = run_walk_forward(eurusd, gbpusd)
    
    # Generate visualizations
    if basic_result:
        visualizer.generate_all_charts(basic_result, walk_forward_result)
    
    # Save results
    if basic_result:
        save_results(basic_result, walk_forward_result, metrics)
    
    print("\n" + "=" * 70)
    print("ANALYSIS COMPLETE")
    print(f"Results saved to: results/")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
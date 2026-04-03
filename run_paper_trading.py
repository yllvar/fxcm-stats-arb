#!/usr/bin/env python3
"""
Paper Trading Entry Point

Run the statistical arbitrage strategy in paper trading mode.

Usage:
    python run_paper_trading.py [--bars MAX_BARS] [--time MAX_MINUTES] [--speed SPEED]
"""

import sys
import os
import argparse
import logging

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'paper_trading'))

from paper_trading.engine import PaperTradingEngine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main entry point"""
    
    parser = argparse.ArgumentParser(description='USD/JPY Trend Following Paper Trading')
    parser.add_argument('--bars', type=int, default=None,
                       help='Maximum bars to process (default: all)')
    parser.add_argument('--time', type=int, default=None,
                       help='Maximum time in minutes (default: unlimited)')
    parser.add_argument('--speed', type=float, default=10.0,
                       help='Playback speed multiplier (default: 10x)')
    parser.add_argument('--capital', type=float, default=10000.0,
                       help='Initial capital (default: $10,000)')
    parser.add_argument('--start', type=int, default=200,
                       help='Starting bar index (default: 200)')
    parser.add_argument('--no-dashboard', action='store_true',
                       help='Disable live dashboard')
    
    args = parser.parse_args()
    
    # Data paths - USD/JPY only (trend following strategy)
    pair1_path = 'data/USDJPY/ohlcv/USDJPY-H1-COMBINED.csv'  # USD/JPY
    pair2_path = None  # Not used for trend following
    
    # Check data files exist
    if not os.path.exists(pair1_path):
        print(f"Error: {pair1_path} not found")
        return
    
    # Create paper trading engine
    engine = PaperTradingEngine(
        initial_capital=args.capital,
        speed=args.speed,
        dashboard_enabled=not args.no_dashboard
    )
    
    # Load data (USD/JPY only for trend following)
    engine.load_data(
        eurusd_path=pair1_path,  # USD/JPY (uses EURUSD parameter name)
        gbpusd_path=None,         # Not used
        start_index=args.start
    )
    
    # Run paper trading
    engine.run(
        max_bars=args.bars,
        max_time_minutes=args.time
    )


if __name__ == "__main__":
    main()
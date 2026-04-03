#!/usr/bin/env python3
"""
Statistical Arbitrage Backtest Runner

Quick script to run the optimized backtest
"""

import sys
import os

# Add scripts to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scripts'))

# Run the optimized backtest
from fast_optimized_stat_arb import main

if __name__ == "__main__":
    main()
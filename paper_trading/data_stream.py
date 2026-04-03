"""
Data Stream Module

Simulates real-time market data from historical data
"""

import pandas as pd
import numpy as np
from typing import Optional, Tuple, Dict
from datetime import datetime, timedelta
import logging
import time
import threading
from queue import Queue

logger = logging.getLogger(__name__)


class DataStream:
    """
    Real-time data stream simulation
    
    Replays historical data as if it were real-time,
    allowing for realistic paper trading testing.
    """
    
    def __init__(self, 
                 eurusd_data: pd.DataFrame,
                 gbpusd_data: pd.DataFrame,
                 speed: float = 1.0,  # 1.0 = real-time, faster = speed up
                 start_index: int = 100):  # Start after enough data for indicators
        """
        Initialize data stream
        
        Args:
            eurusd_data: EUR/USD historical data
            gbpusd_data: GBP/USD historical data
            speed: Playback speed multiplier
            start_index: Starting index in data
        """
        self.eurusd_data = eurusd_data.copy()
        self.gbpusd_data = gbpusd_data.copy()
        self.speed = speed
        self.current_index = start_index
        self.start_index = start_index
        
        # Ensure datetime index
        if 'datetime' in self.eurusd_data.columns:
            self.eurusd_data = self.eurusd_data.set_index('datetime')
        if 'datetime' in self.gbpusd_data.columns:
            self.gbpusd_data = self.gbpusd_data.set_index('datetime')
        
        # Align data
        self._align_data()
        
        # State
        self.is_running = False
        self.data_queue = Queue()
        self.last_update_time = None
        
        logger.info(f"Data stream initialized: {len(self.eurusd_data)} bars, "
                   f"starting at index {start_index}")
    
    def _align_data(self):
        """Align EUR/USD and GBP/USD data"""
        
        # Merge on index
        merged = pd.merge(
            self.eurusd_data[['close', 'high', 'low', 'open', 'volume']].add_prefix('eurusd_'),
            self.gbpusd_data[['close', 'high', 'low', 'open', 'volume']].add_prefix('gbpusd_'),
            left_index=True,
            right_index=True,
            how='inner'
        )
        
        self.aligned_data = merged
        self.timestamps = merged.index.tolist()
        
        logger.info(f"Data aligned: {len(merged)} common bars")
    
    def get_current_data(self) -> Optional[Dict]:
        """
        Get current market data
        
        Returns:
            Dictionary with current bar data or None if at end
        """
        if self.current_index >= len(self.aligned_data):
            return None
        
        current_bar = self.aligned_data.iloc[self.current_index]
        timestamp = self.timestamps[self.current_index]
        
        return {
            'timestamp': timestamp,
            'index': self.current_index,
            'eurusd': {
                'open': current_bar['eurusd_open'],
                'high': current_bar['eurusd_high'],
                'low': current_bar['eurusd_low'],
                'close': current_bar['eurusd_close'],
                'volume': current_bar['eurusd_volume']
            },
            'gbpusd': {
                'open': current_bar['gbpusd_open'],
                'high': current_bar['gbpusd_high'],
                'low': current_bar['gbpusd_low'],
                'close': current_bar['gbpusd_close'],
                'volume': current_bar['gbpusd_volume']
            }
        }
    
    def get_historical_data(self, lookback: int = 100) -> Optional[pd.DataFrame]:
        """
        Get historical data for indicator calculation
        
        Args:
            lookback: Number of bars to look back
            
        Returns:
            DataFrame with historical data
        """
        start_idx = max(0, self.current_index - lookback + 1)
        end_idx = self.current_index + 1
        
        if start_idx >= end_idx:
            return None
        
        return self.aligned_data.iloc[start_idx:end_idx].copy()
    
    def advance(self) -> bool:
        """
        Advance to next bar
        
        Returns:
            True if successfully advanced, False if at end
        """
        if self.current_index >= len(self.aligned_data) - 1:
            return False
        
        self.current_index += 1
        self.last_update_time = datetime.now()
        
        return True
    
    def wait_for_next_bar(self):
        """Wait based on playback speed"""
        if self.speed > 0:
            # Calculate wait time (base: 1 hour for H1 data)
            wait_time = 3600 / self.speed  # seconds
            time.sleep(min(wait_time, 5))  # Cap at 5 seconds
    
    def get_progress(self) -> Tuple[int, int, float]:
        """
        Get progress information
        
        Returns:
            Tuple of (current_index, total_bars, progress_percentage)
        """
        total = len(self.aligned_data)
        current = self.current_index
        progress = (current / total) * 100 if total > 0 else 0
        
        return current, total, progress
    
    def reset(self):
        """Reset stream to start"""
        self.current_index = self.start_index
        logger.info("Data stream reset to start")
    
    def start(self, callback=None):
        """
        Start streaming data
        
        Args:
            callback: Function to call with each new bar
        """
        self.is_running = True
        
        def stream_worker():
            while self.is_running and self.current_index < len(self.aligned_data) - 1:
                data = self.get_current_data()
                if data and callback:
                    callback(data)
                elif data:
                    self.data_queue.put(data)
                
                self.advance()
                self.wait_for_next_bar()
        
        thread = threading.Thread(target=stream_worker, daemon=True)
        thread.start()
        
        logger.info("Data stream started")
    
    def stop(self):
        """Stop streaming data"""
        self.is_running = False
        logger.info("Data stream stopped")
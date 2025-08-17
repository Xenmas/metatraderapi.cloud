"""
MetaTrader API - Market Data Example
===================================

Demonstrates how to retrieve real-time and historical market data
using the MetaTrader API.

Features:
- Real-time price data
- Historical OHLC data
- Symbol information
- Market depth (Level 2 data)
- Economic calendar events
"""

import requests
import pandas as pd
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MarketDataClient:
    """Client for retrieving market data from MetaTrader API"""
    
    def __init__(self, api_key: str, session_id: str, base_url: str = "https://metatraderapi.cloud"):
        self.api_key = api_key
        self.session_id = session_id
        self.base_url = base_url
        self.headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }
    
    def get_symbol_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a trading symbol
        
        Args:
            symbol: Trading symbol (e.g., 'EURUSD')
            
        Returns:
            dict: Symbol information or None if error
        """
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/symbols/{symbol}/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get symbol info: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting symbol info: {e}")
            return None
    
    def get_current_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get current bid/ask prices for a symbol
        
        Args:
            symbol: Trading symbol
            
        Returns:
            dict: Current price data or None if error
        """
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/symbols/{symbol}/price/',
                headers=self.headers,
                timeout=5
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get price: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting price: {e}")
            return None
    
    def get_historical_data(self, symbol: str, timeframe: str, count: int = 100) -> Optional[pd.DataFrame]:
        """
        Get historical OHLC data
        
        Args:
            symbol: Trading symbol
            timeframe: Timeframe (M1, M5, M15, M30, H1, H4, D1, W1, MN1)
            count: Number of bars to retrieve
            
        Returns:
            DataFrame: Historical data or None if error
        """
        try:
            params = {
                'timeframe': timeframe,
                'count': count
            }
            
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/symbols/{symbol}/history/',
                headers=self.headers,
                params=params,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                df = pd.DataFrame(data['bars'])
                df['time'] = pd.to_datetime(df['time'])
                df.set_index('time', inplace=True)
                return df
            else:
                logger.error(f"Failed to get historical data: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting historical data: {e}")
            return None
    
    def get_market_depth(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Get market depth (Level 2 data) for a symbol
        
        Args:
            symbol: Trading symbol
            
        Returns:
            dict: Market depth data or None if error
        """
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/symbols/{symbol}/depth/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get market depth: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting market depth: {e}")
            return None
    
    def get_available_symbols(self) -> Optional[List[Dict[str, Any]]]:
        """
        Get list of all available trading symbols
        
        Returns:
            list: Available symbols or None if error
        """
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/symbols/',
                headers=self.headers,
                timeout=15
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get symbols: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting symbols: {e}")
            return None
    
    def monitor_prices(self, symbols: List[str], interval: int = 1):
        """
        Monitor real-time prices for multiple symbols
        
        Args:
            symbols: List of symbols to monitor
            interval: Update interval in seconds
        """
        logger.info(f"Starting price monitoring for: {', '.join(symbols)}")
        
        try:
            while True:
                for symbol in symbols:
                    price_data = self.get_current_price(symbol)
                    if price_data:
                        bid = price_data.get('bid', 0)
                        ask = price_data.get('ask', 0)
                        spread = ask - bid if ask and bid else 0
                        timestamp = datetime.now().strftime('%H:%M:%S')
                        
                        print(f"{timestamp} | {symbol:8} | Bid: {bid:8.5f} | Ask: {ask:8.5f} | Spread: {spread:6.1f}")
                    else:
                        print(f"{datetime.now().strftime('%H:%M:%S')} | {symbol:8} | ERROR: Could not get price")
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            logger.info("Price monitoring stopped by user")
    
    def calculate_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate common technical indicators
        
        Args:
            df: DataFrame with OHLC data
            
        Returns:
            DataFrame: Data with technical indicators
        """
        # Simple Moving Averages
        df['SMA_20'] = df['close'].rolling(window=20).mean()
        df['SMA_50'] = df['close'].rolling(window=50).mean()
        
        # Exponential Moving Average
        df['EMA_12'] = df['close'].ewm(span=12).mean()
        df['EMA_26'] = df['close'].ewm(span=26).mean()
        
        # MACD
        df['MACD'] = df['EMA_12'] - df['EMA_26']
        df['MACD_Signal'] = df['MACD'].ewm(span=9).mean()
        df['MACD_Histogram'] = df['MACD'] - df['MACD_Signal']
        
        # RSI
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['RSI'] = 100 - (100 / (1 + rs))
        
        # Bollinger Bands
        df['BB_Middle'] = df['close'].rolling(window=20).mean()
        bb_std = df['close'].rolling(window=20).std()
        df['BB_Upper'] = df['BB_Middle'] + (bb_std * 2)
        df['BB_Lower'] = df['BB_Middle'] - (bb_std * 2)
        
        return df
    
    def analyze_market_session(self):
        """Analyze current market session and activity"""
        now = datetime.utcnow()
        hour = now.hour
        
        # Define market sessions (UTC times)
        sessions = {
            'Asian': (23, 8),     # Tokyo: 23:00-08:00 UTC
            'European': (7, 16),  # London: 07:00-16:00 UTC
            'American': (13, 22)  # New York: 13:00-22:00 UTC
        }
        
        active_sessions = []
        for session, (start, end) in sessions.items():
            if start <= end:
                if start <= hour < end:
                    active_sessions.append(session)
            else:  # Session crosses midnight
                if hour >= start or hour < end:
                    active_sessions.append(session)
        
        return {
            'current_utc_hour': hour,
            'active_sessions': active_sessions,
            'market_activity': 'High' if len(active_sessions) >= 2 else 'Medium' if active_sessions else 'Low'
        }

def main():
    """Example usage of MarketDataClient"""
    
    # Get credentials from environment variables
    api_key = os.environ.get('MT_API_KEY')
    session_id = os.environ.get('MT_SESSION_ID')  # You need an active session
    
    if not all([api_key, session_id]):
        print("Please set environment variables: MT_API_KEY, MT_SESSION_ID")
        print("You can get session_id by running session_management.py first")
        return
    
    # Create market data client
    client = MarketDataClient(api_key, session_id)
    
    # Major forex pairs
    major_pairs = ['EURUSD', 'GBPUSD', 'USDJPY', 'USDCHF']
    
    print("=== MetaTrader API Market Data Demo ===\n")
    
    # 1. Analyze market session
    print("📊 Market Session Analysis:")
    session_info = client.analyze_market_session()
    print(f"Current UTC Hour: {session_info['current_utc_hour']:02d}:00")
    print(f"Active Sessions: {', '.join(session_info['active_sessions']) or 'None'}")
    print(f"Market Activity: {session_info['market_activity']}\n")
    
    # 2. Get symbol information
    print("🔍 Symbol Information:")
    for symbol in major_pairs[:2]:  # Just first 2 for demo
        info = client.get_symbol_info(symbol)
        if info:
            print(f"{symbol}: Spread={info.get('spread', 'N/A')} | "
                  f"Digits={info.get('digits', 'N/A')} | "
                  f"Min Volume={info.get('volume_min', 'N/A')}")
    print()
    
    # 3. Get current prices
    print("💰 Current Prices:")
    for symbol in major_pairs:
        price = client.get_current_price(symbol)
        if price:
            bid = price.get('bid', 0)
            ask = price.get('ask', 0)
            spread = (ask - bid) * 10000 if bid and ask else 0  # In pips
            print(f"{symbol:8} | Bid: {bid:8.5f} | Ask: {ask:8.5f} | Spread: {spread:4.1f} pips")
    print()
    
    # 4. Get historical data and analyze
    print("📈 Historical Data & Technical Analysis:")
    symbol = 'EURUSD'
    historical_data = client.get_historical_data(symbol, 'H1', 100)
    
    if historical_data is not None:
        # Calculate technical indicators
        df_with_indicators = client.calculate_technical_indicators(historical_data)
        
        latest = df_with_indicators.iloc[-1]
        print(f"{symbol} Analysis (Latest H1 bar):")
        print(f"Close Price: {latest['close']:.5f}")
        print(f"SMA 20: {latest['SMA_20']:.5f}")
        print(f"RSI: {latest['RSI']:.1f}")
        print(f"MACD: {latest['MACD']:.5f}")
        
        # Trend analysis
        if latest['close'] > latest['SMA_20']:
            trend = "🟢 Bullish (above SMA20)"
        else:
            trend = "🔴 Bearish (below SMA20)"
        print(f"Short-term Trend: {trend}")
        
        # RSI analysis
        if latest['RSI'] > 70:
            rsi_signal = "⚠️ Overbought"
        elif latest['RSI'] < 30:
            rsi_signal = "⚠️ Oversold"
        else:
            rsi_signal = "✅ Neutral"
        print(f"RSI Signal: {rsi_signal}")
        
    print()
    
    # 5. Monitor prices (optional)
    monitor = input("Start real-time price monitoring? (y/n): ").lower().strip()
    if monitor == 'y':
        print("\n🔄 Starting real-time price monitoring...")
        print("Press Ctrl+C to stop\n")
        client.monitor_prices(major_pairs[:3], interval=2)

if __name__ == "__main__":
    main()
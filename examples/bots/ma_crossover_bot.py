"""
MetaTrader API - Moving Average Crossover Trading Bot
====================================================

A complete trading bot that implements the classic Moving Average Crossover strategy.
This bot monitors multiple currency pairs and executes trades when fast MA crosses above/below slow MA.

Strategy Details:
- Fast MA (12-period EMA) vs Slow MA (26-period EMA)
- Buy when fast MA crosses above slow MA
- Sell when fast MA crosses below slow MA
- Risk management with stop loss and take profit
- Position sizing based on account balance

Features:
- Multi-timeframe analysis
- Dynamic position sizing
- Comprehensive risk management
- Real-time monitoring and alerts
- Performance tracking
"""

import requests
import pandas as pd
import numpy as np
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import os
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ma_crossover_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MovingAverageCrossoverBot:
    """
    Moving Average Crossover Trading Bot for MetaTrader API
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.api_key = config['api_key']
        self.session_id = config['session_id']
        self.base_url = config.get('base_url', 'https://metatraderapi.cloud')
        
        # Strategy parameters
        self.symbols = config.get('symbols', ['EURUSD', 'GBPUSD', 'USDJPY'])
        self.timeframe = config.get('timeframe', 'H1')
        self.fast_ma_period = config.get('fast_ma_period', 12)
        self.slow_ma_period = config.get('slow_ma_period', 26)
        
        # Risk management
        self.risk_per_trade = config.get('risk_per_trade', 0.02)  # 2% per trade
        self.stop_loss_atr_multiplier = config.get('stop_loss_atr', 2.0)
        self.take_profit_atr_multiplier = config.get('take_profit_atr', 3.0)
        self.max_positions = config.get('max_positions', 3)
        
        # Bot state
        self.positions = {}
        self.last_signals = {}
        self.performance_stats = {
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'total_profit': 0.0,
            'start_balance': 0.0
        }
        
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        # Initialize performance tracking
        self._initialize_performance_tracking()
    
    def _initialize_performance_tracking(self):
        """Initialize performance tracking with current account balance"""
        try:
            account_info = self.get_account_info()
            if account_info:
                self.performance_stats['start_balance'] = account_info['balance']
                logger.info(f"Performance tracking initialized. Starting balance: ${account_info['balance']:,.2f}")
        except Exception as e:
            logger.error(f"Error initializing performance tracking: {e}")
    
    def get_account_info(self) -> Optional[Dict[str, Any]]:
        """Get current account information"""
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/account-info/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get account info: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting account info: {e}")
            return None
    
    def get_historical_data(self, symbol: str, count: int = 100) -> Optional[pd.DataFrame]:
        """Get historical data for analysis"""
        try:
            params = {
                'timeframe': self.timeframe,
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
                logger.error(f"Failed to get historical data for {symbol}: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting historical data for {symbol}: {e}")
            return None
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate technical indicators"""
        # Exponential Moving Averages
        df['EMA_fast'] = df['close'].ewm(span=self.fast_ma_period).mean()
        df['EMA_slow'] = df['close'].ewm(span=self.slow_ma_period).mean()
        
        # ATR for stop loss calculation
        df['tr1'] = df['high'] - df['low']
        df['tr2'] = abs(df['high'] - df['close'].shift(1))
        df['tr3'] = abs(df['low'] - df['close'].shift(1))
        df['true_range'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
        df['ATR'] = df['true_range'].rolling(window=14).mean()
        
        # Signal generation
        df['signal'] = 0
        df.loc[df['EMA_fast'] > df['EMA_slow'], 'signal'] = 1  # Bullish
        df.loc[df['EMA_fast'] < df['EMA_slow'], 'signal'] = -1  # Bearish
        
        # Crossover detection
        df['signal_diff'] = df['signal'].diff()
        df['bullish_crossover'] = (df['signal_diff'] == 2)  # From -1 to 1
        df['bearish_crossover'] = (df['signal_diff'] == -2)  # From 1 to -1
        
        return df
    
    def analyze_symbol(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Analyze a symbol and generate trading signals"""
        try:
            # Get historical data
            df = self.get_historical_data(symbol, count=150)
            if df is None:
                return None
            
            # Calculate indicators
            df = self.calculate_indicators(df)
            
            # Get latest values
            latest = df.iloc[-1]
            previous = df.iloc[-2]
            
            # Determine signal
            signal = None
            if latest['bullish_crossover']:
                signal = 'BUY'
            elif latest['bearish_crossover']:
                signal = 'SELL'
            
            analysis = {
                'symbol': symbol,
                'signal': signal,
                'current_price': latest['close'],
                'ema_fast': latest['EMA_fast'],
                'ema_slow': latest['EMA_slow'],
                'atr': latest['ATR'],
                'trend_strength': abs(latest['EMA_fast'] - latest['EMA_slow']) / latest['EMA_slow'],
                'time': latest.name
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}")
            return None
    
    def calculate_position_size(self, symbol: str, stop_distance: float) -> float:
        """Calculate position size based on risk management"""
        try:
            account_info = self.get_account_info()
            if not account_info:
                return 0.0
            
            account_balance = account_info['balance']
            risk_amount = account_balance * self.risk_per_trade
            
            # Get symbol info for pip value calculation
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/symbols/{symbol}/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code != 200:
                logger.error(f"Failed to get symbol info for {symbol}")
                return 0.0
            
            symbol_info = response.json()
            
            # Calculate pip value (simplified for major pairs)
            if 'JPY' in symbol:
                pip_size = 0.01
            else:
                pip_size = 0.0001
            
            # Calculate position size
            position_size = risk_amount / (stop_distance / pip_size * 10)  # Assuming $10 per pip for 1 lot
            
            # Round to valid lot size (0.01 minimum)
            position_size = max(0.01, round(position_size, 2))
            
            # Cap position size at reasonable maximum
            max_size = account_balance / 10000  # Max 1 lot per $10k balance
            position_size = min(position_size, max_size)
            
            return position_size
            
        except Exception as e:
            logger.error(f"Error calculating position size for {symbol}: {e}")
            return 0.01  # Default minimum size
    
    def open_trade(self, analysis: Dict[str, Any]) -> bool:
        """Open a new trade based on analysis"""
        try:
            symbol = analysis['symbol']
            signal = analysis['signal']
            current_price = analysis['current_price']
            atr = analysis['atr']
            
            # Calculate stop loss and take profit
            stop_distance = atr * self.stop_loss_atr_multiplier
            tp_distance = atr * self.take_profit_atr_multiplier
            
            if signal == 'BUY':
                stop_loss = current_price - stop_distance
                take_profit = current_price + tp_distance
            else:  # SELL
                stop_loss = current_price + stop_distance
                take_profit = current_price - tp_distance
            
            # Calculate position size
            position_size = self.calculate_position_size(symbol, stop_distance)
            
            # Prepare trade data
            trade_data = {
                "symbol": symbol,
                "trade_type": signal,
                "volume": position_size,
                "stop_loss": round(stop_loss, 5),
                "take_profit": round(take_profit, 5),
                "comment": f"MA Bot {self.fast_ma_period}/{self.slow_ma_period}"
            }
            
            # Execute trade
            response = requests.post(
                f'{self.base_url}/sessions/{self.session_id}/trade/open/',
                json=trade_data,
                headers=self.headers,
                timeout=30
            )
            
            if response.status_code == 200:
                trade_result = response.json()
                
                if trade_result.get('success'):
                    ticket = trade_result['ticket']
                    execution_price = trade_result.get('price', current_price)
                    
                    # Store position info
                    self.positions[symbol] = {
                        'ticket': ticket,
                        'signal': signal,
                        'entry_price': execution_price,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'volume': position_size,
                        'open_time': datetime.now()
                    }
                    
                    logger.info(f"✅ Opened {signal} position for {symbol}")
                    logger.info(f"   Ticket: {ticket}")
                    logger.info(f"   Size: {position_size} lots")
                    logger.info(f"   Entry: {execution_price:.5f}")
                    logger.info(f"   SL: {stop_loss:.5f}")
                    logger.info(f"   TP: {take_profit:.5f}")
                    
                    return True
                else:
                    logger.error(f"Trade execution failed for {symbol}: {trade_result.get('message', 'Unknown error')}")
                    return False
            else:
                logger.error(f"Failed to open trade for {symbol}: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error opening trade for {symbol}: {e}")
            return False
    
    def monitor_positions(self):
        """Monitor and manage existing positions"""
        try:
            if not self.positions:
                return
            
            # Get current positions from broker
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/positions/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code != 200:
                logger.error("Failed to get current positions")
                return
            
            broker_positions = {pos['ticket']: pos for pos in response.json()}
            
            # Check our tracked positions
            positions_to_remove = []
            
            for symbol, position in self.positions.items():
                ticket = position['ticket']
                
                if ticket not in broker_positions:
                    # Position has been closed
                    logger.info(f"Position {ticket} for {symbol} has been closed")
                    
                    # Update performance stats
                    self.performance_stats['total_trades'] += 1
                    # Note: We would need to get the closing price to calculate actual profit
                    
                    positions_to_remove.append(symbol)
                else:
                    # Position is still open, could implement trailing stop here
                    broker_pos = broker_positions[ticket]
                    current_profit = broker_pos.get('profit', 0)
                    
                    logger.debug(f"Position {symbol} ({ticket}): Profit = ${current_profit:.2f}")
            
            # Remove closed positions from tracking
            for symbol in positions_to_remove:
                del self.positions[symbol]
                
        except Exception as e:
            logger.error(f"Error monitoring positions: {e}")
    
    def can_open_new_position(self) -> bool:
        """Check if we can open a new position based on limits"""
        return len(self.positions) < self.max_positions
    
    def update_last_signal(self, symbol: str, signal: str):
        """Update the last signal for a symbol to prevent duplicate trades"""
        self.last_signals[symbol] = {
            'signal': signal,
            'time': datetime.now()
        }
    
    def is_new_signal(self, symbol: str, signal: str) -> bool:
        """Check if this is a new signal (not a duplicate)"""
        if symbol not in self.last_signals:
            return True
        
        last_signal = self.last_signals[symbol]
        
        # Check if signal is different or enough time has passed
        if last_signal['signal'] != signal:
            return True
        
        # Prevent duplicate signals within 1 hour
        time_diff = datetime.now() - last_signal['time']
        return time_diff > timedelta(hours=1)
    
    def run_strategy_cycle(self):
        """Run one complete strategy analysis cycle"""
        logger.info("=" * 50)
        logger.info("Running strategy cycle...")
        
        # Monitor existing positions
        self.monitor_positions()
        
        # Analyze each symbol
        for symbol in self.symbols:
            try:
                # Skip if we already have a position for this symbol
                if symbol in self.positions:
                    logger.debug(f"Skipping {symbol} - already have position")
                    continue
                
                # Skip if we've reached max positions
                if not self.can_open_new_position():
                    logger.info(f"Max positions ({self.max_positions}) reached, skipping new trades")
                    break
                
                # Analyze symbol
                analysis = self.analyze_symbol(symbol)
                if not analysis:
                    continue
                
                signal = analysis['signal']
                
                if signal and self.is_new_signal(symbol, signal):
                    logger.info(f"🔔 {signal} signal detected for {symbol}")
                    logger.info(f"   Price: {analysis['current_price']:.5f}")
                    logger.info(f"   EMA Fast: {analysis['ema_fast']:.5f}")
                    logger.info(f"   EMA Slow: {analysis['ema_slow']:.5f}")
                    logger.info(f"   Trend Strength: {analysis['trend_strength']:.4f}")
                    
                    # Open trade
                    if self.open_trade(analysis):
                        self.update_last_signal(symbol, signal)
                
                # Small delay between symbol analysis
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Error processing {symbol}: {e}")
        
        # Display current status
        self.display_status()
    
    def display_status(self):
        """Display current bot status"""
        account_info = self.get_account_info()
        if account_info:
            balance = account_info['balance']
            equity = account_info['equity']
            
            logger.info(f"💰 Account Status:")
            logger.info(f"   Balance: ${balance:,.2f}")
            logger.info(f"   Equity: ${equity:,.2f}")
            logger.info(f"   Open Positions: {len(self.positions)}")
            
            if self.performance_stats['start_balance'] > 0:
                profit_pct = ((balance - self.performance_stats['start_balance']) / 
                             self.performance_stats['start_balance']) * 100
                logger.info(f"   Total Performance: {profit_pct:+.2f}%")
    
    def save_state(self, filename: str = 'bot_state.json'):
        """Save bot state to file"""
        try:
            state = {
                'positions': self.positions,
                'last_signals': {k: {**v, 'time': v['time'].isoformat()} for k, v in self.last_signals.items()},
                'performance_stats': self.performance_stats
            }
            
            with open(filename, 'w') as f:
                json.dump(state, f, indent=2, default=str)
                
            logger.debug(f"Bot state saved to {filename}")
            
        except Exception as e:
            logger.error(f"Error saving bot state: {e}")
    
    def load_state(self, filename: str = 'bot_state.json'):
        """Load bot state from file"""
        try:
            if os.path.exists(filename):
                with open(filename, 'r') as f:
                    state = json.load(f)
                
                self.positions = state.get('positions', {})
                
                # Convert time strings back to datetime objects
                last_signals = state.get('last_signals', {})
                for symbol, signal_data in last_signals.items():
                    signal_data['time'] = datetime.fromisoformat(signal_data['time'])
                self.last_signals = last_signals
                
                self.performance_stats.update(state.get('performance_stats', {}))
                
                logger.info(f"Bot state loaded from {filename}")
                
        except Exception as e:
            logger.error(f"Error loading bot state: {e}")
    
    def run(self, check_interval: int = 300):
        """
        Run the trading bot continuously
        
        Args:
            check_interval: Seconds between strategy cycles (default: 5 minutes)
        """
        logger.info("🚀 Starting Moving Average Crossover Bot")
        logger.info(f"   Symbols: {', '.join(self.symbols)}")
        logger.info(f"   Timeframe: {self.timeframe}")
        logger.info(f"   MA Periods: {self.fast_ma_period}/{self.slow_ma_period}")
        logger.info(f"   Risk per trade: {self.risk_per_trade*100:.1f}%")
        logger.info(f"   Check interval: {check_interval} seconds")
        
        # Load previous state if exists
        self.load_state()
        
        try:
            while True:
                self.run_strategy_cycle()
                
                # Save state after each cycle
                self.save_state()
                
                logger.info(f"💤 Sleeping for {check_interval} seconds...")
                time.sleep(check_interval)
                
        except KeyboardInterrupt:
            logger.info("🛑 Bot stopped by user")
        except Exception as e:
            logger.error(f"❌ Bot error: {e}")
        finally:
            # Save final state
            self.save_state()
            logger.info("✅ Bot shutdown complete")

def main():
    """Main function to run the trading bot"""
    
    # Configuration
    config = {
        'api_key': os.environ.get('MT_API_KEY'),
        'session_id': os.environ.get('MT_SESSION_ID'),
        'symbols': ['EURUSD', 'GBPUSD', 'USDJPY', 'USDCHF'],
        'timeframe': 'H1',
        'fast_ma_period': 12,
        'slow_ma_period': 26,
        'risk_per_trade': 0.02,  # 2% risk per trade
        'stop_loss_atr': 2.0,
        'take_profit_atr': 3.0,
        'max_positions': 3
    }
    
    # Validate configuration
    if not all([config['api_key'], config['session_id']]):
        print("❌ Error: Please set environment variables MT_API_KEY and MT_SESSION_ID")
        print("Run session_management.py first to get a session ID")
        return
    
    print("📊 MA Crossover Bot Configuration:")
    print(f"   Symbols: {', '.join(config['symbols'])}")
    print(f"   Timeframe: {config['timeframe']}")
    print(f"   MA Periods: {config['fast_ma_period']}/{config['slow_ma_period']}")
    print(f"   Risk per Trade: {config['risk_per_trade']*100:.1f}%")
    print(f"   Max Positions: {config['max_positions']}")
    
    confirm = input("\n✅ Start trading bot? (y/n): ").lower().strip()
    if confirm != 'y':
        print("Bot start cancelled")
        return
    
    # Create and run bot
    bot = MovingAverageCrossoverBot(config)
    bot.run(check_interval=300)  # Check every 5 minutes

if __name__ == "__main__":
    main()
"""
MetaTrader API - Advanced Scalping Bot
=====================================

High-frequency scalping bot that capitalizes on small price movements
in the forex market using technical indicators and market microstructure analysis.

Strategy Features:
- Sub-minute timeframe analysis
- Order flow analysis
- Dynamic spread monitoring
- Rapid position management
- Advanced risk controls

Performance Targets:
- Win rate: 65-75%
- Risk/reward: 1:1.5 minimum
- Max holding time: 15 minutes
- Daily target: 50-100 pips
"""

import requests
import pandas as pd
import numpy as np
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import threading
import queue
import statistics
from collections import deque
import os
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scalping_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MarketMicrostructure:
    """Analyze market microstructure for scalping opportunities"""
    
    def __init__(self, window_size: int = 50):
        self.window_size = window_size
        self.price_history = deque(maxlen=window_size)
        self.volume_history = deque(maxlen=window_size)
        self.spread_history = deque(maxlen=window_size)
        self.tick_times = deque(maxlen=window_size)
    
    def update_tick(self, bid: float, ask: float, volume: int = 0):
        """Update with new tick data"""
        mid_price = (bid + ask) / 2
        spread = ask - bid
        
        self.price_history.append(mid_price)
        self.volume_history.append(volume)
        self.spread_history.append(spread)
        self.tick_times.append(datetime.now())
    
    def get_price_velocity(self) -> float:
        """Calculate price velocity (rate of price change)"""
        if len(self.price_history) < 5:
            return 0.0
        
        prices = list(self.price_history)[-5:]
        times = list(self.tick_times)[-5:]
        
        if len(set(prices)) == 1:  # No price movement
            return 0.0
        
        # Calculate velocity as price change per second
        time_diff = (times[-1] - times[0]).total_seconds()
        price_diff = prices[-1] - prices[0]
        
        return price_diff / max(time_diff, 0.1)  # Avoid division by zero
    
    def get_momentum(self) -> float:
        """Calculate short-term momentum"""
        if len(self.price_history) < 10:
            return 0.0
        
        prices = list(self.price_history)
        recent_prices = prices[-5:]
        older_prices = prices[-10:-5]
        
        recent_avg = sum(recent_prices) / len(recent_prices)
        older_avg = sum(older_prices) / len(older_prices)
        
        return (recent_avg - older_avg) / older_avg if older_avg != 0 else 0.0
    
    def get_spread_quality(self) -> Dict[str, float]:
        """Analyze spread quality and stability"""
        if len(self.spread_history) < 10:
            return {'avg_spread': 0.0, 'spread_volatility': 0.0, 'quality_score': 0.0}
        
        spreads = list(self.spread_history)
        avg_spread = statistics.mean(spreads)
        spread_volatility = statistics.stdev(spreads) if len(spreads) > 1 else 0.0
        
        # Quality score: lower is better (tight, stable spreads)
        quality_score = avg_spread + (spread_volatility * 2)
        
        return {
            'avg_spread': avg_spread,
            'spread_volatility': spread_volatility,
            'quality_score': quality_score
        }
    
    def detect_imbalance(self) -> Dict[str, Any]:
        """Detect order flow imbalance"""
        if len(self.price_history) < 20:
            return {'imbalance': 'NEUTRAL', 'strength': 0.0}
        
        prices = list(self.price_history)
        
        # Calculate price pressure
        recent_high = max(prices[-10:])
        recent_low = min(prices[-10:])
        current_price = prices[-1]
        
        if recent_high == recent_low:
            return {'imbalance': 'NEUTRAL', 'strength': 0.0}
        
        # Normalize position within recent range
        position = (current_price - recent_low) / (recent_high - recent_low)
        
        if position > 0.7:
            return {'imbalance': 'BULLISH', 'strength': position}
        elif position < 0.3:
            return {'imbalance': 'BEARISH', 'strength': 1 - position}
        else:
            return {'imbalance': 'NEUTRAL', 'strength': 0.0}

class ScalpingBot:
    """Advanced scalping bot for MetaTrader API"""
    
    def __init__(self, config: Dict[str, Any]):
        self.api_key = config['api_key']
        self.session_id = config['session_id']
        self.base_url = config.get('base_url', 'https://metatraderapi.cloud')
        
        # Scalping parameters
        self.symbols = config.get('symbols', ['EURUSD', 'GBPUSD', 'USDJPY'])
        self.min_pip_target = config.get('min_pip_target', 3)
        self.max_pip_risk = config.get('max_pip_risk', 2)
        self.max_spread_pips = config.get('max_spread_pips', 1.5)
        self.position_size = config.get('position_size', 0.1)
        
        # Timing parameters
        self.tick_interval = config.get('tick_interval', 1)  # seconds
        self.max_hold_time = config.get('max_hold_time', 900)  # 15 minutes
        self.min_time_between_trades = config.get('min_time_between_trades', 30)  # seconds
        
        # Risk management
        self.max_positions = config.get('max_positions', 2)
        self.daily_pip_target = config.get('daily_pip_target', 50)
        self.daily_pip_limit = config.get('daily_pip_limit', -30)  # Stop loss for the day
        
        # Bot state
        self.positions = {}
        self.market_data = {}
        self.last_trade_time = {}
        self.daily_pips = 0
        self.is_running = False
        
        # Market microstructure analyzers
        self.microstructure = {symbol: MarketMicrostructure() for symbol in self.symbols}
        
        # Threading
        self.data_queue = queue.Queue()
        self.trade_queue = queue.Queue()
        
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        logger.info("Scalping bot initialized")
    
    def get_tick_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get real-time tick data"""
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/symbols/{symbol}/price/',
                headers=self.headers,
                timeout=5
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get tick data for {symbol}: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting tick data for {symbol}: {e}")
            return None
    
    def analyze_scalping_opportunity(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Analyze current market conditions for scalping opportunity"""
        try:
            tick_data = self.get_tick_data(symbol)
            if not tick_data:
                return None
            
            bid = tick_data['bid']
            ask = tick_data['ask']
            spread = ask - bid
            
            # Update microstructure
            self.microstructure[symbol].update_tick(bid, ask)
            
            # Check spread condition
            spread_pips = spread * (10000 if 'JPY' not in symbol else 100)
            if spread_pips > self.max_spread_pips:
                return None
            
            # Get microstructure analysis
            velocity = self.microstructure[symbol].get_price_velocity()
            momentum = self.microstructure[symbol].get_momentum()
            imbalance = self.microstructure[symbol].detect_imbalance()
            spread_quality = self.microstructure[symbol].get_spread_quality()
            
            # Generate signal based on multiple factors
            signal_strength = 0.0
            signal_direction = None
            
            # Momentum component (30% weight)
            if abs(momentum) > 0.0001:  # Minimum momentum threshold
                signal_strength += abs(momentum) * 1000 * 0.3
                signal_direction = 'BUY' if momentum > 0 else 'SELL'
            
            # Velocity component (25% weight)
            if abs(velocity) > 0.00001:  # Minimum velocity threshold
                velocity_contribution = min(abs(velocity) * 100000, 1.0) * 0.25
                signal_strength += velocity_contribution
                
                # Velocity should align with momentum
                if signal_direction:
                    if (signal_direction == 'BUY' and velocity < 0) or \
                       (signal_direction == 'SELL' and velocity > 0):
                        signal_strength *= 0.5  # Reduce strength if misaligned
            
            # Imbalance component (35% weight)
            if imbalance['imbalance'] != 'NEUTRAL' and imbalance['strength'] > 0.6:
                signal_strength += imbalance['strength'] * 0.35
                
                if signal_direction is None:
                    signal_direction = 'BUY' if imbalance['imbalance'] == 'BULLISH' else 'SELL'
                elif ((signal_direction == 'BUY' and imbalance['imbalance'] == 'BEARISH') or
                      (signal_direction == 'SELL' and imbalance['imbalance'] == 'BULLISH')):
                    return None  # Conflicting signals
            
            # Spread quality component (10% weight)
            if spread_quality['quality_score'] < spread_pips * 0.5:  # Good spread quality
                signal_strength += 0.1
            
            # Minimum signal strength threshold
            if signal_strength < 0.6 or signal_direction is None:
                return None
            
            return {
                'symbol': symbol,
                'signal': signal_direction,
                'strength': signal_strength,
                'bid': bid,
                'ask': ask,
                'spread_pips': spread_pips,
                'momentum': momentum,
                'velocity': velocity,
                'imbalance': imbalance,
                'spread_quality': spread_quality,
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            logger.error(f"Error analyzing scalping opportunity for {symbol}: {e}")
            return None
    
    def calculate_pip_value(self, symbol: str) -> float:
        """Calculate pip value for position sizing"""
        if 'JPY' in symbol:
            return 100  # For JPY pairs, 1 pip = 0.01
        else:
            return 10000  # For other pairs, 1 pip = 0.0001
    
    def execute_scalp_trade(self, opportunity: Dict[str, Any]) -> bool:
        """Execute a scalping trade"""
        try:
            symbol = opportunity['symbol']
            signal = opportunity['signal']
            bid = opportunity['bid']
            ask = opportunity['ask']
            
            # Check timing constraints
            last_trade = self.last_trade_time.get(symbol, datetime.min)
            if (datetime.now() - last_trade).total_seconds() < self.min_time_between_trades:
                logger.debug(f"Skipping {symbol} - too soon after last trade")
                return False
            
            # Check position limits
            if len(self.positions) >= self.max_positions:
                logger.debug("Max positions reached, skipping trade")
                return False
            
            # Check daily P&L limits
            if self.daily_pips >= self.daily_pip_target:
                logger.info("Daily pip target reached, stopping trading")
                return False
            
            if self.daily_pips <= self.daily_pip_limit:
                logger.warning("Daily pip limit hit, stopping trading")
                return False
            
            # Calculate entry price, stop loss, and take profit
            pip_value = self.calculate_pip_value(symbol)
            pip_size = 1 / pip_value
            
            if signal == 'BUY':
                entry_price = ask
                stop_loss = entry_price - (self.max_pip_risk * pip_size)
                take_profit = entry_price + (self.min_pip_target * pip_size)
            else:  # SELL
                entry_price = bid
                stop_loss = entry_price + (self.max_pip_risk * pip_size)
                take_profit = entry_price - (self.min_pip_target * pip_size)
            
            # Prepare trade data
            trade_data = {
                "symbol": symbol,
                "trade_type": signal,
                "volume": self.position_size,
                "stop_loss": round(stop_loss, 5),
                "take_profit": round(take_profit, 5),
                "comment": f"Scalp {opportunity['strength']:.2f}"
            }
            
            # Execute trade
            response = requests.post(
                f'{self.base_url}/sessions/{self.session_id}/trade/open/',
                json=trade_data,
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                trade_result = response.json()
                
                if trade_result.get('success'):
                    ticket = trade_result['ticket']
                    
                    # Store position info
                    self.positions[symbol] = {
                        'ticket': ticket,
                        'signal': signal,
                        'entry_price': entry_price,
                        'stop_loss': stop_loss,
                        'take_profit': take_profit,
                        'volume': self.position_size,
                        'open_time': datetime.now(),
                        'opportunity': opportunity
                    }
                    
                    self.last_trade_time[symbol] = datetime.now()
                    
                    logger.info(f"🚀 Scalp trade opened: {signal} {symbol}")
                    logger.info(f"   Ticket: {ticket}")
                    logger.info(f"   Entry: {entry_price:.5f}")
                    logger.info(f"   SL: {stop_loss:.5f} ({self.max_pip_risk} pips)")
                    logger.info(f"   TP: {take_profit:.5f} ({self.min_pip_target} pips)")
                    logger.info(f"   Signal strength: {opportunity['strength']:.2f}")
                    
                    return True
                else:
                    logger.error(f"Trade execution failed: {trade_result.get('message', 'Unknown error')}")
                    return False
            else:
                logger.error(f"Failed to execute trade: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error executing scalp trade: {e}")
            return False
    
    def monitor_positions(self):
        """Monitor and manage existing scalping positions"""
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
            positions_to_remove = []
            
            for symbol, position in self.positions.items():
                ticket = position['ticket']
                
                # Check if position still exists
                if ticket not in broker_positions:
                    logger.info(f"Position {ticket} for {symbol} has been closed")
                    
                    # Calculate approximate P&L in pips (simplified)
                    pip_value = self.calculate_pip_value(symbol)
                    # We would need the closing price to calculate exact pips
                    # For now, we'll estimate based on TP/SL
                    
                    positions_to_remove.append(symbol)
                    continue
                
                # Check maximum hold time
                hold_time = (datetime.now() - position['open_time']).total_seconds()
                if hold_time > self.max_hold_time:
                    logger.info(f"Closing {symbol} position due to max hold time")
                    self.close_position(ticket)
                    positions_to_remove.append(symbol)
            
            # Remove closed positions from tracking
            for symbol in positions_to_remove:
                del self.positions[symbol]
                
        except Exception as e:
            logger.error(f"Error monitoring positions: {e}")
    
    def close_position(self, ticket: str) -> bool:
        """Close a specific position"""
        try:
            response = requests.post(
                f'{self.base_url}/sessions/{self.session_id}/trade/close/',
                json={'ticket': ticket},
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    logger.info(f"Position {ticket} closed successfully")
                    return True
                else:
                    logger.error(f"Failed to close position {ticket}: {result.get('message')}")
                    return False
            else:
                logger.error(f"Failed to close position {ticket}: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error closing position {ticket}: {e}")
            return False
    
    def data_feed_worker(self):
        """Worker thread for continuous data feed"""
        logger.info("Data feed worker started")
        
        while self.is_running:
            try:
                for symbol in self.symbols:
                    opportunity = self.analyze_scalping_opportunity(symbol)
                    if opportunity:
                        self.data_queue.put(opportunity)
                
                time.sleep(self.tick_interval)
                
            except Exception as e:
                logger.error(f"Error in data feed worker: {e}")
                time.sleep(5)
        
        logger.info("Data feed worker stopped")
    
    def trade_execution_worker(self):
        """Worker thread for trade execution"""
        logger.info("Trade execution worker started")
        
        while self.is_running:
            try:
                # Check for new opportunities
                if not self.data_queue.empty():
                    opportunity = self.data_queue.get(timeout=1)
                    
                    # Filter high-quality opportunities
                    if opportunity['strength'] > 0.75:  # High threshold for scalping
                        self.execute_scalp_trade(opportunity)
                
                # Monitor existing positions
                self.monitor_positions()
                
                time.sleep(1)
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Error in trade execution worker: {e}")
                time.sleep(5)
        
        logger.info("Trade execution worker stopped")
    
    def display_status(self):
        """Display current bot status"""
        logger.info("=" * 60)
        logger.info("SCALPING BOT STATUS")
        logger.info("=" * 60)
        
        # Account info
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/account-info/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                account = response.json()
                logger.info(f"💰 Balance: ${account['balance']:,.2f}")
                logger.info(f"💰 Equity: ${account['equity']:,.2f}")
            
        except Exception as e:
            logger.warning(f"Could not get account info: {e}")
        
        # Trading status
        logger.info(f"📊 Daily P&L: {self.daily_pips:+.1f} pips")
        logger.info(f"📊 Open Positions: {len(self.positions)}")
        logger.info(f"📊 Target: {self.daily_pip_target} pips")
        logger.info(f"📊 Limit: {self.daily_pip_limit} pips")
        
        # Current positions
        if self.positions:
            logger.info("📋 Open Positions:")
            for symbol, pos in self.positions.items():
                hold_time = (datetime.now() - pos['open_time']).total_seconds() / 60
                logger.info(f"   {symbol}: {pos['signal']} | Hold: {hold_time:.1f}min | Ticket: {pos['ticket']}")
    
    def run(self):
        """Run the scalping bot"""
        logger.info("🚀 Starting Advanced Scalping Bot")
        logger.info(f"   Symbols: {', '.join(self.symbols)}")
        logger.info(f"   Target: {self.min_pip_target} pips | Risk: {self.max_pip_risk} pips")
        logger.info(f"   Max Spread: {self.max_spread_pips} pips")
        logger.info(f"   Position Size: {self.position_size} lots")
        logger.info(f"   Max Hold Time: {self.max_hold_time/60:.1f} minutes")
        
        self.is_running = True
        
        # Start worker threads
        data_thread = threading.Thread(target=self.data_feed_worker, daemon=True)
        trade_thread = threading.Thread(target=self.trade_execution_worker, daemon=True)
        
        data_thread.start()
        trade_thread.start()
        
        try:
            # Main monitoring loop
            status_interval = 0
            while self.is_running:
                time.sleep(10)  # Check every 10 seconds
                
                status_interval += 10
                if status_interval >= 300:  # Display status every 5 minutes
                    self.display_status()
                    status_interval = 0
                
                # Check daily limits
                if self.daily_pips >= self.daily_pip_target:
                    logger.info("✅ Daily target reached! Stopping bot.")
                    break
                
                if self.daily_pips <= self.daily_pip_limit:
                    logger.warning("❌ Daily limit hit! Stopping bot.")
                    break
                    
        except KeyboardInterrupt:
            logger.info("🛑 Bot stopped by user")
        finally:
            self.is_running = False
            
            # Close all positions
            if self.positions:
                logger.info("Closing all open positions...")
                for symbol, position in self.positions.items():
                    self.close_position(position['ticket'])
            
            logger.info("✅ Scalping bot shutdown complete")

def main():
    """Main function to run the scalping bot"""
    
    # Configuration
    config = {
        'api_key': os.environ.get('MT_API_KEY'),
        'session_id': os.environ.get('MT_SESSION_ID'),
        'symbols': ['EURUSD', 'GBPUSD'],  # Start with major pairs only
        'min_pip_target': 4,      # Minimum profit target
        'max_pip_risk': 3,        # Maximum risk per trade
        'max_spread_pips': 1.0,   # Maximum allowed spread
        'position_size': 0.01,    # Conservative position size
        'tick_interval': 1,       # Check every second
        'max_hold_time': 600,     # 10 minutes max hold
        'min_time_between_trades': 60,  # 1 minute between trades
        'max_positions': 1,       # Very conservative
        'daily_pip_target': 20,   # Conservative daily target
        'daily_pip_limit': -15    # Conservative daily stop
    }
    
    # Validate configuration
    if not all([config['api_key'], config['session_id']]):
        print("❌ Error: Please set environment variables MT_API_KEY and MT_SESSION_ID")
        return
    
    print("⚡ ADVANCED SCALPING BOT")
    print("=" * 40)
    print(f"Symbols: {', '.join(config['symbols'])}")
    print(f"Target/Risk: {config['min_pip_target']}/{config['max_pip_risk']} pips")
    print(f"Max Spread: {config['max_spread_pips']} pips")
    print(f"Position Size: {config['position_size']} lots")
    print(f"Daily Target: {config['daily_pip_target']} pips")
    print(f"Daily Limit: {config['daily_pip_limit']} pips")
    
    print("\n⚠️  WARNING: This is a high-frequency scalping bot.")
    print("It will make rapid trades with tight stops.")
    print("Ensure you understand the risks before proceeding.")
    
    confirm = input("\n✅ Start scalping bot? (yes/no): ").lower().strip()
    if confirm != 'yes':
        print("Bot start cancelled")
        return
    
    # Create and run bot
    bot = ScalpingBot(config)
    bot.run()

if __name__ == "__main__":
    main()
"""
MetaTrader API - Grid Trading Bot
================================

Advanced grid trading system that places buy and sell orders at predetermined
intervals above and below the current market price.

Strategy Features:
- Dynamic grid adjustment based on volatility
- Risk management with maximum grid size
- Profit-taking mechanisms
- Hedging capabilities
- Market condition adaptation

Grid Types Supported:
- Classic Grid: Fixed intervals
- Dynamic Grid: ATR-based intervals
- Fibonacci Grid: Fibonacci-based levels
- Martingale Grid: Progressive position sizing
"""

import requests
import pandas as pd
import numpy as np
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import math
import threading
import json
import os
from enum import Enum

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('grid_trading_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class GridType(Enum):
    """Grid trading strategy types"""
    CLASSIC = "classic"
    DYNAMIC = "dynamic"
    FIBONACCI = "fibonacci"
    MARTINGALE = "martingale"

class GridLevel:
    """Represents a single level in the trading grid"""
    
    def __init__(self, price: float, level_type: str, order_id: Optional[str] = None,
                 position_size: float = 0.1, is_filled: bool = False):
        self.price = price
        self.level_type = level_type  # 'BUY' or 'SELL'
        self.order_id = order_id
        self.position_size = position_size
        self.is_filled = is_filled
        self.created_at = datetime.now()
        self.filled_at = None
    
    def __repr__(self):
        status = "FILLED" if self.is_filled else "PENDING"
        return f"GridLevel({self.level_type} @ {self.price:.5f}, {status})"

class GridTradingBot:
    """Advanced Grid Trading Bot for MetaTrader API"""
    
    def __init__(self, config: Dict[str, Any]):
        self.api_key = config['api_key']
        self.session_id = config['session_id']
        self.base_url = config.get('base_url', 'https://metatraderapi.cloud')
        
        # Grid configuration
        self.symbol = config.get('symbol', 'EURUSD')
        self.grid_type = GridType(config.get('grid_type', 'classic'))
        self.grid_size = config.get('grid_size', 10)  # Number of levels each side
        self.grid_step_pips = config.get('grid_step_pips', 20)  # Pips between levels
        self.base_position_size = config.get('base_position_size', 0.01)
        
        # Risk management
        self.max_total_lots = config.get('max_total_lots', 1.0)
        self.max_drawdown_pct = config.get('max_drawdown_pct', 0.2)  # 20%
        self.take_profit_pips = config.get('take_profit_pips', 30)
        
        # Dynamic grid parameters
        self.atr_period = config.get('atr_period', 14)
        self.atr_multiplier = config.get('atr_multiplier', 1.5)
        self.volatility_adjustment = config.get('volatility_adjustment', True)
        
        # Martingale parameters
        self.martingale_multiplier = config.get('martingale_multiplier', 1.5)
        self.max_martingale_level = config.get('max_martingale_level', 5)
        
        # Bot state
        self.grid_levels = {'BUY': [], 'SELL': []}
        self.center_price = 0.0
        self.total_unrealized_pnl = 0.0
        self.grid_initialized = False
        self.is_running = False
        
        # Performance tracking
        self.stats = {
            'total_trades': 0,
            'profitable_trades': 0,
            'total_profit': 0.0,
            'max_drawdown': 0.0,
            'grid_resets': 0
        }
        
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        logger.info(f"Grid Trading Bot initialized for {self.symbol}")
        logger.info(f"Grid Type: {self.grid_type.value}")
        logger.info(f"Grid Size: {self.grid_size} levels each side")
    
    def get_current_price(self) -> Optional[float]:
        """Get current market price"""
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/symbols/{self.symbol}/price/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return (data['bid'] + data['ask']) / 2
            else:
                logger.error(f"Failed to get price: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting current price: {e}")
            return None
    
    def get_historical_data(self, count: int = 100) -> Optional[pd.DataFrame]:
        """Get historical data for analysis"""
        try:
            params = {
                'timeframe': 'H1',
                'count': count
            }
            
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/symbols/{self.symbol}/history/',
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
    
    def calculate_atr(self) -> float:
        """Calculate Average True Range for dynamic grid sizing"""
        try:
            df = self.get_historical_data(self.atr_period + 10)
            if df is None:
                return self.grid_step_pips / 10000  # Fallback to fixed step
            
            # Calculate True Range
            df['tr1'] = df['high'] - df['low']
            df['tr2'] = abs(df['high'] - df['close'].shift(1))
            df['tr3'] = abs(df['low'] - df['close'].shift(1))
            df['true_range'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
            
            # Calculate ATR
            atr = df['true_range'].rolling(window=self.atr_period).mean().iloc[-1]
            return atr
            
        except Exception as e:
            logger.error(f"Error calculating ATR: {e}")
            return self.grid_step_pips / 10000  # Fallback
    
    def calculate_pip_size(self) -> float:
        """Calculate pip size for the symbol"""
        if 'JPY' in self.symbol:
            return 0.01  # For JPY pairs, 1 pip = 0.01
        else:
            return 0.0001  # For other pairs, 1 pip = 0.0001
    
    def calculate_grid_step(self) -> float:
        """Calculate dynamic grid step based on volatility"""
        if self.grid_type == GridType.DYNAMIC:
            atr = self.calculate_atr()
            step = atr * self.atr_multiplier
            logger.debug(f"Dynamic grid step: {step:.5f} (ATR: {atr:.5f})")
            return step
        elif self.grid_type == GridType.FIBONACCI:
            base_step = self.grid_step_pips * self.calculate_pip_size()
            return base_step
        else:
            return self.grid_step_pips * self.calculate_pip_size()
    
    def calculate_fibonacci_levels(self, center_price: float, step: float) -> List[float]:
        """Calculate Fibonacci-based grid levels"""
        fib_ratios = [0.236, 0.382, 0.5, 0.618, 0.786, 1.0, 1.272, 1.618, 2.0, 2.618]
        
        levels = []
        for ratio in fib_ratios[:self.grid_size]:
            buy_level = center_price - (step * ratio)
            sell_level = center_price + (step * ratio)
            levels.extend([buy_level, sell_level])
        
        return sorted(levels)
    
    def calculate_position_size(self, level: int, side: str) -> float:
        """Calculate position size for grid level"""
        if self.grid_type == GridType.MARTINGALE:
            # Progressive sizing for martingale
            multiplier = min(self.martingale_multiplier ** level, 
                           self.martingale_multiplier ** self.max_martingale_level)
            return self.base_position_size * multiplier
        else:
            # Fixed size for other strategies
            return self.base_position_size
    
    def initialize_grid(self) -> bool:
        """Initialize the trading grid"""
        try:
            current_price = self.get_current_price()
            if current_price is None:
                logger.error("Cannot initialize grid - no current price")
                return False
            
            self.center_price = current_price
            self.grid_levels = {'BUY': [], 'SELL': []}
            
            step = self.calculate_grid_step()
            
            if self.grid_type == GridType.FIBONACCI:
                # Fibonacci grid
                fib_levels = self.calculate_fibonacci_levels(current_price, step)
                
                for i, price in enumerate(fib_levels):
                    if price < current_price:
                        # Buy level
                        position_size = self.calculate_position_size(i // 2, 'BUY')
                        level = GridLevel(price, 'BUY', position_size=position_size)
                        self.grid_levels['BUY'].append(level)
                    else:
                        # Sell level
                        position_size = self.calculate_position_size(i // 2, 'SELL')
                        level = GridLevel(price, 'SELL', position_size=position_size)
                        self.grid_levels['SELL'].append(level)
            else:
                # Classic, Dynamic, or Martingale grid
                for i in range(1, self.grid_size + 1):
                    # Buy levels (below current price)
                    buy_price = current_price - (step * i)
                    buy_size = self.calculate_position_size(i, 'BUY')
                    buy_level = GridLevel(buy_price, 'BUY', position_size=buy_size)
                    self.grid_levels['BUY'].append(buy_level)
                    
                    # Sell levels (above current price)
                    sell_price = current_price + (step * i)
                    sell_size = self.calculate_position_size(i, 'SELL')
                    sell_level = GridLevel(sell_price, 'SELL', position_size=sell_size)
                    self.grid_levels['SELL'].append(sell_level)
            
            # Place initial grid orders
            self.place_grid_orders()
            
            self.grid_initialized = True
            logger.info(f"Grid initialized with {len(self.grid_levels['BUY'])} buy and {len(self.grid_levels['SELL'])} sell levels")
            logger.info(f"Center price: {current_price:.5f}")
            logger.info(f"Grid step: {step:.5f}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error initializing grid: {e}")
            return False
    
    def place_grid_orders(self):
        """Place pending orders for all grid levels"""
        try:
            for side in ['BUY', 'SELL']:
                for level in self.grid_levels[side]:
                    if level.order_id is None and not level.is_filled:
                        self.place_grid_order(level)
                        time.sleep(0.1)  # Small delay between orders
                        
        except Exception as e:
            logger.error(f"Error placing grid orders: {e}")
    
    def place_grid_order(self, level: GridLevel) -> bool:
        """Place a single grid order"""
        try:
            # Determine order type
            current_price = self.get_current_price()
            if current_price is None:
                return False
            
            if level.level_type == 'BUY':
                if level.price < current_price:
                    order_type = 'BUY_LIMIT'
                else:
                    order_type = 'BUY_STOP'
            else:  # SELL
                if level.price > current_price:
                    order_type = 'SELL_LIMIT'
                else:
                    order_type = 'SELL_STOP'
            
            # Calculate take profit
            if level.level_type == 'BUY':
                take_profit = level.price + (self.take_profit_pips * self.calculate_pip_size())
            else:
                take_profit = level.price - (self.take_profit_pips * self.calculate_pip_size())
            
            # Prepare order data
            order_data = {
                "symbol": self.symbol,
                "trade_type": order_type,
                "volume": level.position_size,
                "price": round(level.price, 5),
                "take_profit": round(take_profit, 5),
                "comment": f"Grid {level.level_type} Level"
            }
            
            # Place order
            response = requests.post(
                f'{self.base_url}/sessions/{self.session_id}/orders/place/',
                json=order_data,
                headers=self.headers,
                timeout=15
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    level.order_id = result['order_id']
                    logger.debug(f"Grid order placed: {level.level_type} @ {level.price:.5f}")
                    return True
                else:
                    logger.error(f"Failed to place grid order: {result.get('message')}")
                    return False
            else:
                logger.error(f"Failed to place grid order: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error placing grid order: {e}")
            return False
    
    def check_filled_orders(self):
        """Check for filled grid orders and update levels"""
        try:
            # Get current positions
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/positions/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code != 200:
                logger.error("Failed to get positions")
                return
            
            positions = response.json()
            position_tickets = {pos['ticket'] for pos in positions}
            
            # Check grid levels
            for side in ['BUY', 'SELL']:
                for level in self.grid_levels[side]:
                    if level.order_id and not level.is_filled:
                        # Check if order became a position (was filled)
                        if level.order_id in position_tickets:
                            level.is_filled = True
                            level.filled_at = datetime.now()
                            self.stats['total_trades'] += 1
                            
                            logger.info(f"✅ Grid level filled: {level.level_type} @ {level.price:.5f}")
                            
                            # Place new grid level if needed
                            self.expand_grid(side, level)
            
            # Check for closed positions (take profit hit)
            self.check_closed_positions()
            
        except Exception as e:
            logger.error(f"Error checking filled orders: {e}")
    
    def expand_grid(self, side: str, filled_level: GridLevel):
        """Expand grid by adding new level when one is filled"""
        try:
            step = self.calculate_grid_step()
            
            if side == 'BUY':
                # Add new buy level below the filled one
                new_price = filled_level.price - step
                new_size = self.calculate_position_size(len(self.grid_levels['BUY']) + 1, 'BUY')
            else:
                # Add new sell level above the filled one
                new_price = filled_level.price + step
                new_size = self.calculate_position_size(len(self.grid_levels['SELL']) + 1, 'SELL')
            
            # Check risk limits
            total_lots = sum(level.position_size for levels in self.grid_levels.values() for level in levels)
            if total_lots + new_size > self.max_total_lots:
                logger.warning("Max total lots reached, not expanding grid")
                return
            
            # Create and place new level
            new_level = GridLevel(new_price, side, position_size=new_size)
            self.grid_levels[side].append(new_level)
            
            self.place_grid_order(new_level)
            logger.info(f"🔄 Grid expanded: New {side} level @ {new_price:.5f}")
            
        except Exception as e:
            logger.error(f"Error expanding grid: {e}")
    
    def check_closed_positions(self):
        """Check for positions closed by take profit"""
        try:
            # Get trade history for recent closures
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/history/',
                headers=self.headers,
                params={'limit': 50},
                timeout=10
            )
            
            if response.status_code == 200:
                history = response.json()
                
                # Check for recent closures
                for trade in history:
                    if trade.get('close_time'):
                        close_time = datetime.fromisoformat(trade['close_time'])
                        if close_time > datetime.now() - timedelta(minutes=5):
                            # Recent closure, likely from take profit
                            profit = trade.get('profit', 0)
                            self.stats['total_profit'] += profit
                            
                            if profit > 0:
                                self.stats['profitable_trades'] += 1
                                logger.info(f"💰 Take profit hit: +${profit:.2f}")
            
        except Exception as e:
            logger.error(f"Error checking closed positions: {e}")
    
    def calculate_unrealized_pnl(self) -> float:
        """Calculate total unrealized P&L"""
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/positions/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                positions = response.json()
                total_pnl = sum(pos.get('profit', 0) for pos in positions)
                return total_pnl
            else:
                return 0.0
                
        except Exception as e:
            logger.error(f"Error calculating unrealized P&L: {e}")
            return 0.0
    
    def check_risk_limits(self) -> bool:
        """Check if risk limits are exceeded"""
        try:
            # Get account info
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/account-info/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code != 200:
                return True  # Continue if can't check
            
            account = response.json()
            balance = account['balance']
            equity = account['equity']
            
            # Calculate drawdown
            drawdown = (balance - equity) / balance if balance > 0 else 0
            
            if drawdown > self.max_drawdown_pct:
                logger.warning(f"Max drawdown exceeded: {drawdown*100:.1f}%")
                return False
            
            # Update max drawdown stat
            if drawdown > self.stats['max_drawdown']:
                self.stats['max_drawdown'] = drawdown
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking risk limits: {e}")
            return True
    
    def reset_grid(self):
        """Reset the entire grid (emergency function)"""
        try:
            logger.info("🔄 Resetting grid...")
            
            # Cancel all pending orders
            for side in ['BUY', 'SELL']:
                for level in self.grid_levels[side]:
                    if level.order_id and not level.is_filled:
                        self.cancel_order(level.order_id)
            
            # Close all positions (optional - usually you'd want to keep profitable ones)
            # self.close_all_positions()
            
            # Reinitialize grid
            self.grid_initialized = False
            time.sleep(5)  # Wait for orders to cancel
            
            if self.initialize_grid():
                self.stats['grid_resets'] += 1
                logger.info("✅ Grid reset complete")
            else:
                logger.error("❌ Grid reset failed")
                
        except Exception as e:
            logger.error(f"Error resetting grid: {e}")
    
    def cancel_order(self, order_id: str) -> bool:
        """Cancel a pending order"""
        try:
            response = requests.post(
                f'{self.base_url}/sessions/{self.session_id}/orders/cancel/',
                json={'order_id': order_id},
                headers=self.headers,
                timeout=10
            )
            
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Error canceling order {order_id}: {e}")
            return False
    
    def display_status(self):
        """Display current grid status"""
        logger.info("=" * 60)
        logger.info("GRID TRADING BOT STATUS")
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
                logger.info(f"💰 Margin: ${account.get('margin', 0):,.2f}")
        
        except Exception as e:
            logger.warning(f"Could not get account info: {e}")
        
        # Grid status
        current_price = self.get_current_price()
        if current_price:
            logger.info(f"📊 Current Price: {current_price:.5f}")
            logger.info(f"📊 Center Price: {self.center_price:.5f}")
            logger.info(f"📊 Price Deviation: {(current_price - self.center_price):.5f}")
        
        # Grid levels
        buy_levels = len([l for l in self.grid_levels['BUY'] if not l.is_filled])
        sell_levels = len([l for l in self.grid_levels['SELL'] if not l.is_filled])
        filled_levels = len([l for levels in self.grid_levels.values() for l in levels if l.is_filled])
        
        logger.info(f"📋 Active Buy Levels: {buy_levels}")
        logger.info(f"📋 Active Sell Levels: {sell_levels}")
        logger.info(f"📋 Filled Levels: {filled_levels}")
        
        # Performance stats
        logger.info(f"📈 Total Trades: {self.stats['total_trades']}")
        logger.info(f"📈 Profitable Trades: {self.stats['profitable_trades']}")
        logger.info(f"📈 Total Profit: ${self.stats['total_profit']:,.2f}")
        logger.info(f"📈 Max Drawdown: {self.stats['max_drawdown']*100:.1f}%")
        logger.info(f"📈 Grid Resets: {self.stats['grid_resets']}")
        
        # Unrealized P&L
        unrealized_pnl = self.calculate_unrealized_pnl()
        logger.info(f"💹 Unrealized P&L: ${unrealized_pnl:+,.2f}")
    
    def save_state(self, filename: str = 'grid_state.json'):
        """Save grid state to file"""
        try:
            state = {
                'center_price': self.center_price,
                'grid_initialized': self.grid_initialized,
                'stats': self.stats,
                'grid_levels': {
                    'BUY': [{'price': l.price, 'position_size': l.position_size, 'is_filled': l.is_filled} 
                           for l in self.grid_levels['BUY']],
                    'SELL': [{'price': l.price, 'position_size': l.position_size, 'is_filled': l.is_filled} 
                            for l in self.grid_levels['SELL']]
                }
            }
            
            with open(filename, 'w') as f:
                json.dump(state, f, indent=2)
                
            logger.debug(f"Grid state saved to {filename}")
            
        except Exception as e:
            logger.error(f"Error saving grid state: {e}")
    
    def run(self, status_interval: int = 300):
        """
        Run the grid trading bot
        
        Args:
            status_interval: Seconds between status displays
        """
        logger.info("🚀 Starting Grid Trading Bot")
        logger.info(f"   Symbol: {self.symbol}")
        logger.info(f"   Grid Type: {self.grid_type.value}")
        logger.info(f"   Grid Size: {self.grid_size} levels each side")
        logger.info(f"   Base Position Size: {self.base_position_size} lots")
        logger.info(f"   Max Total Lots: {self.max_total_lots}")
        
        # Initialize grid
        if not self.initialize_grid():
            logger.error("Failed to initialize grid, aborting")
            return
        
        self.is_running = True
        last_status_time = 0
        
        try:
            while self.is_running:
                # Check filled orders and manage grid
                self.check_filled_orders()
                
                # Check risk limits
                if not self.check_risk_limits():
                    logger.warning("Risk limits exceeded, stopping bot")
                    break
                
                # Display status periodically
                current_time = time.time()
                if current_time - last_status_time >= status_interval:
                    self.display_status()
                    self.save_state()
                    last_status_time = current_time
                
                # Wait before next cycle
                time.sleep(30)  # Check every 30 seconds
                
        except KeyboardInterrupt:
            logger.info("🛑 Bot stopped by user")
        except Exception as e:
            logger.error(f"❌ Bot error: {e}")
        finally:
            self.is_running = False
            self.save_state()
            logger.info("✅ Grid trading bot shutdown complete")

def main():
    """Main function to run the grid trading bot"""
    
    # Configuration
    config = {
        'api_key': os.environ.get('MT_API_KEY'),
        'session_id': os.environ.get('MT_SESSION_ID'),
        'symbol': 'EURUSD',
        'grid_type': 'classic',  # classic, dynamic, fibonacci, martingale
        'grid_size': 5,          # Number of levels each side
        'grid_step_pips': 30,    # Pips between levels
        'base_position_size': 0.01,
        'max_total_lots': 0.5,
        'max_drawdown_pct': 0.15,  # 15%
        'take_profit_pips': 40,
        'atr_period': 14,
        'atr_multiplier': 1.5,
        'volatility_adjustment': True
    }
    
    # Validate configuration
    if not all([config['api_key'], config['session_id']]):
        print("❌ Error: Please set environment variables MT_API_KEY and MT_SESSION_ID")
        return
    
    print("📊 GRID TRADING BOT")
    print("=" * 40)
    print(f"Symbol: {config['symbol']}")
    print(f"Grid Type: {config['grid_type']}")
    print(f"Grid Size: {config['grid_size']} levels each side")
    print(f"Grid Step: {config['grid_step_pips']} pips")
    print(f"Base Position: {config['base_position_size']} lots")
    print(f"Max Total Lots: {config['max_total_lots']}")
    print(f"Take Profit: {config['take_profit_pips']} pips")
    print(f"Max Drawdown: {config['max_drawdown_pct']*100:.0f}%")
    
    print("\n⚠️  WARNING: Grid trading can lead to significant drawdowns")
    print("in trending markets. Ensure you understand the risks.")
    
    confirm = input("\n✅ Start grid trading bot? (yes/no): ").lower().strip()
    if confirm != 'yes':
        print("Bot start cancelled")
        return
    
    # Create and run bot
    bot = GridTradingBot(config)
    bot.run(status_interval=300)  # Status every 5 minutes

if __name__ == "__main__":
    main()
# MetaTrader API Python Examples

[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![API Status](https://img.shields.io/badge/API-Live-brightgreen.svg)](https://metatraderapi.cloud/status/)
[![Documentation](https://img.shields.io/badge/docs-latest-blue.svg)](https://metatraderapi.cloud/api/documentation/)

> **Professional Python examples for MetaTrader API integration. Build automated trading systems, implement sophisticated strategies, and integrate with MetaTrader 5 using our enterprise-grade REST API.**

## 🚀 Quick Start

Get your MetaTrader API key and start trading in minutes:

```python
import requests
import os

# Your API credentials
API_KEY = os.environ.get('MT_API_KEY')
BASE_URL = 'https://metatraderapi.cloud'

# Start a trading session
session_data = {
    "account_id": "your_mt5_account_id",
    "password": "your_mt5_password", 
    "server": "YourBroker-Demo"
}

response = requests.post(
    f'{BASE_URL}/sessions/start/',
    json=session_data,
    headers={'Authorization': f'Bearer {API_KEY}'}
)

session_id = response.json()['session_id']
print(f"✅ Session started: {session_id}")
```

## 📚 Table of Contents

- [🏗️ Installation](#️-installation)
- [🔑 Authentication](#-authentication)
- [📖 Basic Examples](#-basic-examples)
- [🤖 Trading Bots](#-trading-bots)
- [📊 Technical Analysis](#-technical-analysis)
- [⚡ Advanced Strategies](#-advanced-strategies)
- [📈 Portfolio Management](#-portfolio-management)
- [🔧 Utilities](#-utilities)
- [📋 API Reference](#-api-reference)
- [💬 Support](#-support)

## 🏗️ Installation

### Prerequisites

- **Python 3.8+**
- **MetaTrader API Account** ([Sign up free](https://metatraderapi.cloud/accounts/signup/))
- **MT5 Trading Account** (Demo or Live)

### Required Packages

```bash
pip install -r requirements.txt
```

### Environment Setup

Create a `.env` file with your credentials:

```env
MT_API_KEY=your_api_key_here
MT_ACCOUNT_ID=your_mt5_account_id
MT_PASSWORD=your_mt5_password
MT_SERVER=YourBroker-Demo
```

## 🔑 Authentication

All examples use the MetaTrader API authentication system:

```python
import os
from dotenv import load_dotenv

load_dotenv()

# API Configuration
API_KEY = os.environ.get('MT_API_KEY')
BASE_URL = 'https://metatraderapi.cloud'

# Standard headers for all requests
headers = {
    'Authorization': f'Bearer {API_KEY}',
    'Content-Type': 'application/json'
}
```

## 📖 Basic Examples

### 1. Session Management

**File**: [`examples/basic/session_management.py`](examples/basic/session_management.py)

```python
"""
Basic session management example
Start, monitor, and close MetaTrader sessions
"""

import requests
import time
from config import API_KEY, BASE_URL, headers

def start_session():
    """Start a new MetaTrader session"""
    session_data = {
        "account_id": os.environ.get('MT_ACCOUNT_ID'),
        "password": os.environ.get('MT_PASSWORD'),
        "server": os.environ.get('MT_SERVER')
    }
    
    response = requests.post(
        f'{BASE_URL}/sessions/start/',
        json=session_data,
        headers=headers
    )
    
    if response.status_code == 200:
        return response.json()['session_id']
    else:
        raise Exception(f"Failed to start session: {response.text}")

def get_account_info(session_id):
    """Get account information"""
    response = requests.get(
        f'{BASE_URL}/sessions/{session_id}/account-info/',
        headers=headers
    )
    return response.json()

if __name__ == "__main__":
    session_id = start_session()
    print(f"Session ID: {session_id}")
    
    account = get_account_info(session_id)
    print(f"Account Balance: ${account['balance']:.2f}")
```

### 2. Market Data

**File**: [`examples/basic/market_data.py`](examples/basic/market_data.py)

```python
"""
Real-time market data example
Get live prices, spreads, and market information
"""

import requests
from config import headers, BASE_URL

def get_symbol_info(session_id, symbol="EURUSD"):
    """Get real-time symbol information"""
    response = requests.get(
        f'{BASE_URL}/sessions/{session_id}/symbols/{symbol}/',
        headers=headers
    )
    return response.json()

def get_multiple_symbols(session_id, symbols=["EURUSD", "GBPUSD", "USDJPY"]):
    """Get information for multiple symbols"""
    symbol_data = {}
    for symbol in symbols:
        symbol_data[symbol] = get_symbol_info(session_id, symbol)
    return symbol_data

# Example usage
if __name__ == "__main__":
    from session_management import start_session
    
    session_id = start_session()
    
    # Get EURUSD information
    eurusd = get_symbol_info(session_id, "EURUSD")
    print(f"EURUSD - Bid: {eurusd['bid']}, Ask: {eurusd['ask']}, Spread: {eurusd['spread']} points")
    
    # Get multiple symbols
    symbols = get_multiple_symbols(session_id)
    for symbol, data in symbols.items():
        print(f"{symbol} - Bid: {data['bid']:.5f}, Ask: {data['ask']:.5f}")
```

### 3. Simple Trading

**File**: [`examples/basic/simple_trading.py`](examples/basic/simple_trading.py)

```python
"""
Simple trading example
Open, modify, and close trades
"""

import requests
from config import headers, BASE_URL

def open_trade(session_id, symbol, trade_type, volume=0.1, stop_loss=None, take_profit=None):
    """Open a new trade"""
    trade_data = {
        "symbol": symbol,
        "trade_type": trade_type,
        "volume": volume,
        "comment": f"Python API - {trade_type} {symbol}"
    }
    
    if stop_loss:
        trade_data["stop_loss"] = stop_loss
    if take_profit:
        trade_data["take_profit"] = take_profit
    
    response = requests.post(
        f'{BASE_URL}/sessions/{session_id}/trade/open/',
        json=trade_data,
        headers=headers
    )
    
    return response.json()

def get_positions(session_id):
    """Get all open positions"""
    response = requests.get(
        f'{BASE_URL}/sessions/{session_id}/positions/',
        headers=headers
    )
    return response.json()

def close_trade(session_id, ticket):
    """Close a specific trade"""
    response = requests.post(
        f'{BASE_URL}/sessions/{session_id}/trade/close/',
        json={"ticket": ticket},
        headers=headers
    )
    return response.json()

# Example usage
if __name__ == "__main__":
    from session_management import start_session
    from market_data import get_symbol_info
    
    session_id = start_session()
    
    # Get current price for calculation
    symbol_info = get_symbol_info(session_id, "EURUSD")
    current_price = symbol_info['bid']
    
    # Open a BUY trade with stop loss and take profit
    trade = open_trade(
        session_id=session_id,
        symbol="EURUSD",
        trade_type="BUY",
        volume=0.1,
        stop_loss=current_price - 0.0050,  # 50 pips stop loss
        take_profit=current_price + 0.0100  # 100 pips take profit
    )
    
    if trade.get('success'):
        print(f"✅ Trade opened: Ticket {trade['ticket']}")
        
        # Get all positions
        positions = get_positions(session_id)
        print(f"Open positions: {len(positions)}")
        
        # Close the trade (for demo purposes)
        # close_result = close_trade(session_id, trade['ticket'])
        # print(f"Trade closed: {close_result}")
    else:
        print(f"❌ Failed to open trade: {trade.get('error')}")
```

## 🤖 Trading Bots

### Moving Average Crossover Bot

**File**: [`examples/bots/ma_crossover_bot.py`](examples/bots/ma_crossover_bot.py)

```python
"""
Moving Average Crossover Trading Bot
Implements a classic MA crossover strategy with risk management
"""

import requests
import pandas as pd
import numpy as np
import time
from datetime import datetime
from config import headers, BASE_URL

class MACrossoverBot:
    def __init__(self, session_id, symbol="EURUSD", fast_period=10, slow_period=20):
        self.session_id = session_id
        self.symbol = symbol
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.position = None
        self.volume = 0.1
        
    def get_historical_data(self, count=100):
        """Get historical price data"""
        response = requests.get(
            f'{BASE_URL}/sessions/{self.session_id}/history/',
            params={
                'symbol': self.symbol,
                'timeframe': 'M5',
                'count': count
            },
            headers=headers
        )
        
        data = response.json()
        df = pd.DataFrame(data['rates'])
        df['time'] = pd.to_datetime(df['time'], unit='s')
        df.set_index('time', inplace=True)
        return df
    
    def calculate_signals(self, df):
        """Calculate MA crossover signals"""
        # Calculate moving averages
        df['ma_fast'] = df['close'].rolling(window=self.fast_period).mean()
        df['ma_slow'] = df['close'].rolling(window=self.slow_period).mean()
        
        # Get latest values
        current_fast = df['ma_fast'].iloc[-1]
        current_slow = df['ma_slow'].iloc[-1]
        prev_fast = df['ma_fast'].iloc[-2]
        prev_slow = df['ma_slow'].iloc[-2]
        
        # Check for crossover
        if prev_fast <= prev_slow and current_fast > current_slow:
            return 'BUY'
        elif prev_fast >= prev_slow and current_fast < current_slow:
            return 'SELL'
        else:
            return 'HOLD'
    
    def execute_trade(self, signal):
        """Execute trade based on signal"""
        if signal == 'HOLD':
            return False
            
        # Close existing position if opposite signal
        if self.position and self.position['type'] != signal:
            self.close_position()
        
        # Open new position if none exists
        if not self.position:
            current_price = self.get_current_price()
            
            trade_data = {
                "symbol": self.symbol,
                "trade_type": signal,
                "volume": self.volume,
                "stop_loss": self.calculate_stop_loss(signal, current_price),
                "take_profit": self.calculate_take_profit(signal, current_price),
                "comment": f"MA Bot {signal}"
            }
            
            response = requests.post(
                f'{BASE_URL}/sessions/{self.session_id}/trade/open/',
                json=trade_data,
                headers=headers
            )
            
            result = response.json()
            if result.get('success'):
                self.position = result
                print(f"✅ Opened {signal} position: {result['ticket']}")
                return True
            else:
                print(f"❌ Failed to open position: {result.get('error')}")
                return False
    
    def get_current_price(self):
        """Get current market price"""
        response = requests.get(
            f'{BASE_URL}/sessions/{self.session_id}/symbols/{self.symbol}/',
            headers=headers
        )
        return response.json()['bid']
    
    def calculate_stop_loss(self, signal, current_price, pips=50):
        """Calculate stop loss price"""
        pip_value = 0.0001  # For EURUSD
        
        if signal == 'BUY':
            return current_price - (pips * pip_value)
        else:
            return current_price + (pips * pip_value)
    
    def calculate_take_profit(self, signal, current_price, pips=100):
        """Calculate take profit price"""
        pip_value = 0.0001  # For EURUSD
        
        if signal == 'BUY':
            return current_price + (pips * pip_value)
        else:
            return current_price - (pips * pip_value)
    
    def close_position(self):
        """Close current position"""
        if self.position:
            response = requests.post(
                f'{BASE_URL}/sessions/{self.session_id}/trade/close/',
                json={'ticket': self.position['ticket']},
                headers=headers
            )
            
            result = response.json()
            if result.get('success'):
                print(f"✅ Closed position: {self.position['ticket']}")
                self.position = None
            else:
                print(f"❌ Failed to close position: {result.get('error')}")
    
    def run(self, interval=300):
        """Main bot loop"""
        print(f"🤖 MA Crossover Bot started for {self.symbol}")
        print(f"📊 Strategy: MA({self.fast_period}/{self.slow_period}) Crossover")
        
        while True:
            try:
                # Get historical data
                df = self.get_historical_data()
                
                # Calculate signal
                signal = self.calculate_signals(df)
                print(f"[{datetime.now()}] Signal: {signal}")
                
                # Execute trade if needed
                self.execute_trade(signal)
                
                # Wait for next iteration
                time.sleep(interval)
                
            except KeyboardInterrupt:
                print("\n🛑 Bot stopped by user")
                if self.position:
                    self.close_position()
                break
            except Exception as e:
                print(f"❌ Error: {e}")
                time.sleep(interval)

# Example usage
if __name__ == "__main__":
    from session_management import start_session
    
    session_id = start_session()
    bot = MACrossoverBot(session_id, 'EURUSD')
    bot.run(interval=300)  # Run every 5 minutes
```

## 📊 Technical Analysis

### Technical Indicators

**File**: [`examples/analysis/technical_indicators.py`](examples/analysis/technical_indicators.py)

```python
"""
Technical Analysis with MetaTrader API
Comprehensive technical indicators implementation
"""

import pandas as pd
import numpy as np
import talib
import requests
from config import headers, BASE_URL

class TechnicalAnalyzer:
    def __init__(self, session_id):
        self.session_id = session_id
        
    def get_ohlc_data(self, symbol, timeframe='H1', count=200):
        """Get OHLC data for analysis"""
        response = requests.get(
            f'{BASE_URL}/sessions/{self.session_id}/history/',
            params={
                'symbol': symbol,
                'timeframe': timeframe,
                'count': count
            },
            headers=headers
        )
        
        data = response.json()
        df = pd.DataFrame(data['rates'])
        df['time'] = pd.to_datetime(df['time'], unit='s')
        df.set_index('time', inplace=True)
        return df
    
    def add_moving_averages(self, df):
        """Add various moving averages"""
        df['SMA_20'] = talib.SMA(df['close'], timeperiod=20)
        df['EMA_20'] = talib.EMA(df['close'], timeperiod=20)
        df['WMA_20'] = talib.WMA(df['close'], timeperiod=20)
        return df
    
    def add_momentum_indicators(self, df):
        """Add momentum indicators"""
        df['RSI'] = talib.RSI(df['close'], timeperiod=14)
        df['MACD'], df['MACD_signal'], df['MACD_hist'] = talib.MACD(
            df['close'], fastperiod=12, slowperiod=26, signalperiod=9
        )
        df['STOCH_K'], df['STOCH_D'] = talib.STOCH(
            df['high'], df['low'], df['close']
        )
        return df
    
    def add_volatility_indicators(self, df):
        """Add volatility indicators"""
        df['ATR'] = talib.ATR(df['high'], df['low'], df['close'])
        df['BB_upper'], df['BB_middle'], df['BB_lower'] = talib.BBANDS(
            df['close'], timeperiod=20
        )
        return df
    
    def add_volume_indicators(self, df):
        """Add volume indicators"""
        df['OBV'] = talib.OBV(df['close'], df['volume'])
        df['AD'] = talib.AD(df['high'], df['low'], df['close'], df['volume'])
        return df
    
    def comprehensive_analysis(self, symbol, timeframe='H1'):
        """Perform comprehensive technical analysis"""
        # Get data
        df = self.get_ohlc_data(symbol, timeframe)
        
        # Add all indicators
        df = self.add_moving_averages(df)
        df = self.add_momentum_indicators(df)
        df = self.add_volatility_indicators(df)
        df = self.add_volume_indicators(df)
        
        return df
    
    def get_trading_signals(self, df):
        """Generate trading signals from multiple indicators"""
        latest = df.iloc[-1]
        signals = {}
        
        # RSI signals
        if latest['RSI'] < 30:
            signals['RSI'] = 'BUY'
        elif latest['RSI'] > 70:
            signals['RSI'] = 'SELL'
        else:
            signals['RSI'] = 'NEUTRAL'
        
        # MACD signals
        if latest['MACD'] > latest['MACD_signal']:
            signals['MACD'] = 'BUY'
        else:
            signals['MACD'] = 'SELL'
        
        # Bollinger Bands signals
        if latest['close'] < latest['BB_lower']:
            signals['BB'] = 'BUY'
        elif latest['close'] > latest['BB_upper']:
            signals['BB'] = 'SELL'
        else:
            signals['BB'] = 'NEUTRAL'
        
        # Moving Average signals
        if latest['close'] > latest['SMA_20']:
            signals['MA'] = 'BUY'
        else:
            signals['MA'] = 'SELL'
        
        # Combine signals (majority vote)
        buy_count = sum(1 for s in signals.values() if s == 'BUY')
        sell_count = sum(1 for s in signals.values() if s == 'SELL')
        
        if buy_count > sell_count:
            overall_signal = 'BUY'
            strength = buy_count / len(signals)
        elif sell_count > buy_count:
            overall_signal = 'SELL'
            strength = sell_count / len(signals)
        else:
            overall_signal = 'HOLD'
            strength = 0
        
        return {
            'signal': overall_signal,
            'strength': strength,
            'indicators': signals,
            'latest_values': {
                'RSI': latest['RSI'],
                'MACD': latest['MACD'],
                'ATR': latest['ATR'],
                'close': latest['close'],
                'BB_upper': latest['BB_upper'],
                'BB_lower': latest['BB_lower']
            }
        }

# Example usage
if __name__ == "__main__":
    from session_management import start_session
    
    session_id = start_session()
    analyzer = TechnicalAnalyzer(session_id)
    
    # Perform analysis
    df = analyzer.comprehensive_analysis('EURUSD', 'H1')
    signals = analyzer.get_trading_signals(df)
    
    print(f"Overall Signal: {signals['signal']} (Strength: {signals['strength']:.2%})")
    print("\nIndicator Signals:")
    for indicator, signal in signals['indicators'].items():
        print(f"  {indicator}: {signal}")
    
    print("\nLatest Values:")
    for key, value in signals['latest_values'].items():
        if isinstance(value, float):
            print(f"  {key}: {value:.5f}")
        else:
            print(f"  {key}: {value}")
```

## 📈 Portfolio Management

### Risk Management System

**File**: [`examples/portfolio/risk_manager.py`](examples/portfolio/risk_manager.py)

```python
"""
Advanced Risk Management System
Comprehensive risk controls for portfolio management
"""

import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from config import headers, BASE_URL

class RiskManager:
    def __init__(self, session_id):
        self.session_id = session_id
        self.max_daily_loss = 0.05  # 5% max daily loss
        self.max_positions = 5
        self.max_risk_per_trade = 0.02  # 2% risk per trade
        self.max_correlation = 0.7
        
    def get_account_info(self):
        """Get current account information"""
        response = requests.get(
            f'{BASE_URL}/sessions/{self.session_id}/account-info/',
            headers=headers
        )
        return response.json()
    
    def get_positions(self):
        """Get all open positions"""
        response = requests.get(
            f'{BASE_URL}/sessions/{self.session_id}/positions/',
            headers=headers
        )
        return response.json()
    
    def calculate_daily_pnl(self):
        """Calculate daily P&L"""
        # Get today's trades
        end_date = datetime.now()
        start_date = end_date - timedelta(days=1)
        
        response = requests.get(
            f'{BASE_URL}/sessions/{self.session_id}/history/deals/',
            params={
                'from': start_date.isoformat(),
                'to': end_date.isoformat()
            },
            headers=headers
        )
        
        deals = response.json()
        daily_pnl = sum(deal.get('profit', 0) for deal in deals)
        return daily_pnl
    
    def check_daily_loss_limit(self):
        """Check if daily loss limit is exceeded"""
        account = self.get_account_info()
        daily_pnl = self.calculate_daily_pnl()
        
        if daily_pnl < 0:
            loss_percentage = abs(daily_pnl) / account['balance']
            return loss_percentage < self.max_daily_loss
        return True
    
    def check_position_limit(self):
        """Check if position limit is exceeded"""
        positions = self.get_positions()
        return len(positions) < self.max_positions
    
    def calculate_position_size(self, symbol, stop_distance, risk_amount=None):
        """Calculate optimal position size based on risk"""
        account = self.get_account_info()
        
        if risk_amount is None:
            risk_amount = account['balance'] * self.max_risk_per_trade
        
        # Get symbol information for pip value calculation
        response = requests.get(
            f'{BASE_URL}/sessions/{self.session_id}/symbols/{symbol}/',
            headers=headers
        )
        symbol_info = response.json()
        
        # Calculate pip value (simplified for major pairs)
        pip_value = 1.0  # This should be calculated based on symbol
        
        # Calculate position size
        position_size = risk_amount / (stop_distance * pip_value)
        
        # Round to valid lot size
        return round(position_size, 2)
    
    def calculate_portfolio_var(self, confidence=0.95):
        """Calculate Value at Risk for the portfolio"""
        positions = self.get_positions()
        
        if not positions:
            return 0
        
        # Get historical data for all positions
        portfolio_values = []
        
        for position in positions:
            symbol = position['symbol']
            volume = position['volume']
            
            # Get historical price data
            response = requests.get(
                f'{BASE_URL}/sessions/{self.session_id}/history/',
                params={
                    'symbol': symbol,
                    'timeframe': 'D1',
                    'count': 100
                },
                headers=headers
            )
            
            hist_data = response.json()
            df = pd.DataFrame(hist_data['rates'])
            
            # Calculate daily returns
            df['returns'] = df['close'].pct_change()
            position_returns = df['returns'] * volume * position.get('profit', 0)
            portfolio_values.append(position_returns)
        
        # Calculate portfolio returns
        if portfolio_values:
            portfolio_returns = pd.concat(portfolio_values, axis=1).sum(axis=1)
            var = portfolio_returns.quantile(1 - confidence)
            return abs(var)
        
        return 0
    
    def validate_trade(self, symbol, trade_type, volume, stop_loss=None):
        """Validate if a trade meets risk criteria"""
        checks = {
            'daily_loss': self.check_daily_loss_limit(),
            'position_limit': self.check_position_limit(),
            'valid_params': True
        }
        
        # Validate trade parameters
        if volume <= 0:
            checks['valid_params'] = False
        
        # Calculate risk if stop loss provided
        if stop_loss:
            current_price = self.get_current_price(symbol)
            stop_distance = abs(current_price - stop_loss)
            
            # Check if position size is appropriate
            max_volume = self.calculate_position_size(symbol, stop_distance)
            if volume > max_volume:
                checks['position_sizing'] = False
            else:
                checks['position_sizing'] = True
        
        return all(checks.values()), checks
    
    def get_current_price(self, symbol):
        """Get current market price"""
        response = requests.get(
            f'{BASE_URL}/sessions/{self.session_id}/symbols/{symbol}/',
            headers=headers
        )
        return response.json()['bid']
    
    def emergency_close_all(self):
        """Emergency function to close all positions"""
        positions = self.get_positions()
        
        for position in positions:
            try:
                response = requests.post(
                    f'{BASE_URL}/sessions/{self.session_id}/trade/close/',
                    json={'ticket': position['ticket']},
                    headers=headers
                )
                
                if response.json().get('success'):
                    print(f"✅ Emergency closed: {position['ticket']}")
                else:
                    print(f"❌ Failed to close: {position['ticket']}")
                    
            except Exception as e:
                print(f"❌ Error closing {position['ticket']}: {e}")
    
    def get_risk_report(self):
        """Generate comprehensive risk report"""
        account = self.get_account_info()
        positions = self.get_positions()
        daily_pnl = self.calculate_daily_pnl()
        var = self.calculate_portfolio_var()
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'account_balance': account['balance'],
            'account_equity': account['equity'],
            'open_positions': len(positions),
            'daily_pnl': daily_pnl,
            'daily_pnl_percent': (daily_pnl / account['balance']) * 100,
            'portfolio_var_95': var,
            'risk_limits': {
                'max_daily_loss': self.max_daily_loss * 100,
                'max_positions': self.max_positions,
                'max_risk_per_trade': self.max_risk_per_trade * 100
            },
            'risk_status': {
                'daily_loss_ok': self.check_daily_loss_limit(),
                'position_limit_ok': self.check_position_limit()
            }
        }
        
        return report

# Example usage
if __name__ == "__main__":
    from session_management import start_session
    
    session_id = start_session()
    risk_manager = RiskManager(session_id)
    
    # Get risk report
    report = risk_manager.get_risk_report()
    
    print("📊 Risk Management Report")
    print(f"Balance: ${report['account_balance']:.2f}")
    print(f"Equity: ${report['account_equity']:.2f}")
    print(f"Open Positions: {report['open_positions']}")
    print(f"Daily P&L: ${report['daily_pnl']:.2f} ({report['daily_pnl_percent']:.2f}%)")
    print(f"Portfolio VaR (95%): ${report['portfolio_var_95']:.2f}")
    
    print("\n🚦 Risk Status:")
    for check, status in report['risk_status'].items():
        status_icon = "✅" if status else "❌"
        print(f"  {status_icon} {check}: {'OK' if status else 'VIOLATION'}")
    
    # Validate a sample trade
    valid, checks = risk_manager.validate_trade('EURUSD', 'BUY', 0.1, 1.0950)
    print(f"\n📋 Trade Validation: {'✅ APPROVED' if valid else '❌ REJECTED'}")
    for check, result in checks.items():
        print(f"  {check}: {'✅' if result else '❌'}")
```

## 📋 Configuration Files

### requirements.txt

**File**: [`requirements.txt`](requirements.txt)

```txt
requests>=2.28.0
pandas>=1.5.0
numpy>=1.21.0
python-dotenv>=0.19.0
TA-Lib>=0.4.24
scikit-learn>=1.1.0
matplotlib>=3.5.0
seaborn>=0.11.0
plotly>=5.10.0
jupyter>=1.0.0
websocket-client>=1.4.0
schedule>=1.1.0
```

### config.py

**File**: [`config.py`](config.py)

```python
"""
Configuration file for MetaTrader API examples
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Configuration
API_KEY = os.environ.get('MT_API_KEY')
BASE_URL = 'https://metatraderapi.cloud'

if not API_KEY:
    raise ValueError("MT_API_KEY environment variable is required")

# Standard headers for all requests
headers = {
    'Authorization': f'Bearer {API_KEY}',
    'Content-Type': 'application/json'
}

# Trading Configuration
DEFAULT_VOLUME = 0.1
DEFAULT_STOP_LOSS_PIPS = 50
DEFAULT_TAKE_PROFIT_PIPS = 100

# Risk Management
MAX_DAILY_LOSS_PERCENT = 5.0
MAX_POSITIONS = 5
MAX_RISK_PER_TRADE_PERCENT = 2.0

# Symbols Configuration
MAJOR_PAIRS = [
    'EURUSD', 'GBPUSD', 'USDJPY', 'USDCHF',
    'AUDUSD', 'USDCAD', 'NZDUSD'
]

MINOR_PAIRS = [
    'EURGBP', 'EURJPY', 'EURCHF', 'GBPJPY',
    'GBPCHF', 'CHFJPY', 'AUDJPY', 'CADJPY'
]

# Timeframes
TIMEFRAMES = {
    'M1': 'M1',    # 1 minute
    'M5': 'M5',    # 5 minutes  
    'M15': 'M15',  # 15 minutes
    'M30': 'M30',  # 30 minutes
    'H1': 'H1',    # 1 hour
    'H4': 'H4',    # 4 hours
    'D1': 'D1',    # 1 day
    'W1': 'W1',    # 1 week
    'MN1': 'MN1'   # 1 month
}

# Logging Configuration
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('metatrader_api.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
```

### .env.example

**File**: [`.env.example`](.env.example)

```env
# MetaTrader API Configuration
MT_API_KEY=your_api_key_here
MT_ACCOUNT_ID=your_mt5_account_id
MT_PASSWORD=your_mt5_password
MT_SERVER=YourBroker-Demo

# Optional: Trading Configuration
DEFAULT_VOLUME=0.1
MAX_POSITIONS=5
RISK_PER_TRADE=2.0
```

## 🚀 Advanced Examples

### Multi-Timeframe Analysis Bot

**File**: [`examples/advanced/multi_timeframe_bot.py`](examples/advanced/multi_timeframe_bot.py)

```python
"""
Multi-Timeframe Analysis Trading Bot
Combines signals from multiple timeframes for robust trading decisions
"""

import requests
import pandas as pd
import numpy as np
from datetime import datetime
from config import headers, BASE_URL, logger

class MultiTimeframeBot:
    def __init__(self, session_id, symbol='EURUSD'):
        self.session_id = session_id
        self.symbol = symbol
        self.timeframes = ['M15', 'H1', 'H4']
        self.position = None
        
    def get_multi_timeframe_data(self):
        """Get data from multiple timeframes"""
        data = {}
        
        for tf in self.timeframes:
            response = requests.get(
                f'{BASE_URL}/sessions/{self.session_id}/history/',
                params={
                    'symbol': self.symbol,
                    'timeframe': tf,
                    'count': 100
                },
                headers=headers
            )
            
            tf_data = response.json()
            df = pd.DataFrame(tf_data['rates'])
            df['time'] = pd.to_datetime(df['time'], unit='s')
            df.set_index('time', inplace=True)
            
            # Add technical indicators
            df['sma_20'] = df['close'].rolling(20).mean()
            df['sma_50'] = df['close'].rolling(50).mean()
            df['rsi'] = self.calculate_rsi(df['close'])
            
            data[tf] = df
            
        return data
    
    def calculate_rsi(self, prices, period=14):
        """Calculate RSI"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def analyze_trend(self, data):
        """Analyze trend across multiple timeframes"""
        trends = {}
        
        for tf, df in data.items():
            latest = df.iloc[-1]
            
            # Trend analysis
            if latest['sma_20'] > latest['sma_50']:
                trends[tf] = 'BULLISH'
            elif latest['sma_20'] < latest['sma_50']:
                trends[tf] = 'BEARISH'
            else:
                trends[tf] = 'NEUTRAL'
                
        return trends
    
    def get_consensus_signal(self, data):
        """Get consensus signal from all timeframes"""
        trends = self.analyze_trend(data)
        
        bullish_count = sum(1 for trend in trends.values() if trend == 'BULLISH')
        bearish_count = sum(1 for trend in trends.values() if trend == 'BEARISH')
        
        if bullish_count >= 2:
            return 'BUY'
        elif bearish_count >= 2:
            return 'SELL'
        else:
            return 'HOLD'
    
    def execute_strategy(self):
        """Execute the multi-timeframe strategy"""
        logger.info(f"Analyzing {self.symbol} across timeframes: {self.timeframes}")
        
        # Get multi-timeframe data
        data = self.get_multi_timeframe_data()
        
        # Get consensus signal
        signal = self.get_consensus_signal(data)
        
        logger.info(f"Consensus signal: {signal}")
        
        # Execute trade based on signal
        if signal in ['BUY', 'SELL'] and not self.position:
            self.open_position(signal)
        elif self.position and signal == 'HOLD':
            self.close_position()
    
    def open_position(self, signal):
        """Open a new position"""
        current_price = self.get_current_price()
        
        trade_data = {
            "symbol": self.symbol,
            "trade_type": signal,
            "volume": 0.1,
            "stop_loss": self.calculate_stop_loss(signal, current_price),
            "take_profit": self.calculate_take_profit(signal, current_price),
            "comment": f"Multi-TF Bot {signal}"
        }
        
        response = requests.post(
            f'{BASE_URL}/sessions/{self.session_id}/trade/open/',
            json=trade_data,
            headers=headers
        )
        
        result = response.json()
        if result.get('success'):
            self.position = result
            logger.info(f"✅ Opened {signal} position: {result['ticket']}")
        else:
            logger.error(f"❌ Failed to open position: {result.get('error')}")
    
    def close_position(self):
        """Close current position"""
        if self.position:
            response = requests.post(
                f'{BASE_URL}/sessions/{self.session_id}/trade/close/',
                json={'ticket': self.position['ticket']},
                headers=headers
            )
            
            result = response.json()
            if result.get('success'):
                logger.info(f"✅ Closed position: {self.position['ticket']}")
                self.position = None
            else:
                logger.error(f"❌ Failed to close position: {result.get('error')}")
    
    def get_current_price(self):
        """Get current market price"""
        response = requests.get(
            f'{BASE_URL}/sessions/{self.session_id}/symbols/{self.symbol}/',
            headers=headers
        )
        return response.json()['bid']
    
    def calculate_stop_loss(self, signal, current_price, pips=50):
        """Calculate stop loss"""
        pip_value = 0.0001
        
        if signal == 'BUY':
            return current_price - (pips * pip_value)
        else:
            return current_price + (pips * pip_value)
    
    def calculate_take_profit(self, signal, current_price, pips=100):
        """Calculate take profit"""
        pip_value = 0.0001
        
        if signal == 'BUY':
            return current_price + (pips * pip_value)
        else:
            return current_price - (pips * pip_value)

# Example usage
if __name__ == "__main__":
    from session_management import start_session
    
    session_id = start_session()
    bot = MultiTimeframeBot(session_id, 'EURUSD')
    
    # Run analysis
    bot.execute_strategy()
```

## 📚 Documentation

### API Reference

For complete API documentation, visit: [https://metatraderapi.cloud/api/documentation/](https://metatraderapi.cloud/api/documentation/)

### Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/sessions/start/` | POST | Start new trading session |
| `/sessions/{id}/account-info/` | GET | Get account information |
| `/sessions/{id}/symbols/{symbol}/` | GET | Get symbol information |
| `/sessions/{id}/trade/open/` | POST | Open new trade |
| `/sessions/{id}/trade/close/` | POST | Close existing trade |
| `/sessions/{id}/positions/` | GET | Get open positions |
| `/sessions/{id}/history/` | GET | Get historical data |

### Error Handling

All API responses include proper error handling:

```python
response = requests.post(endpoint, json=data, headers=headers)

if response.status_code == 200:
    result = response.json()
    if result.get('success'):
        # Handle successful response
        pass
    else:
        # Handle API error
        print(f"API Error: {result.get('error')}")
else:
    # Handle HTTP error
    print(f"HTTP Error {response.status_code}: {response.text}")
```

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guidelines](CONTRIBUTING.md) for details.

### Development Setup

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Install dependencies: `pip install -r requirements.txt`
4. Make your changes
5. Run tests: `python -m pytest tests/`
6. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 💬 Support

- **Documentation**: [https://metatraderapi.cloud/guides/](https://metatraderapi.cloud/guides/)
- **API Reference**: [https://metatraderapi.cloud/api/documentation/](https://metatraderapi.cloud/api/documentation/)
- **Interactive API**: [https://metatraderapi.cloud/swagger/](https://metatraderapi.cloud/swagger/)
- **Email**: [support@metatraderapi.cloud](mailto:support@metatraderapi.cloud)
- **Issues**: [GitHub Issues](https://github.com/metatraderapi/python-examples/issues)

## 🏷️ Keywords

`metatrader-api` `mt5-api` `python-trading` `algorithmic-trading` `forex-api` `trading-bot` `metatrader-python` `automated-trading` `forex-automation` `mt5-integration` `trading-algorithms` `financial-api` `quantitative-trading` `python-finance` `trading-strategies`

---

⭐ **Star this repository if it helped you build better trading applications!**

[![Star History Chart](https://api.star-history.com/svg?repos=metatraderapi/python-examples&type=Date)](https://star-history.com/#metatraderapi/python-examples&Date)
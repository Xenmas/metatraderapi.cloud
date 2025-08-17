"""
MetaTrader API Configuration
===========================

Central configuration file for MetaTrader API examples and trading bots.
Handles environment variables, API settings, and default parameters.

Usage:
    from config import Config
    
    config = Config()
    api_client = MetaTraderAPI(config.api_key, config.base_url)
"""

import os
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class TradingConfig:
    """Trading strategy configuration"""
    risk_per_trade: float = 0.02  # 2% risk per trade
    max_positions: int = 5
    max_daily_loss: float = 0.05  # 5% max daily loss
    stop_loss_atr_multiplier: float = 2.0
    take_profit_atr_multiplier: float = 3.0
    trailing_stop_enabled: bool = True
    trailing_stop_distance: float = 50  # pips

@dataclass
class RiskManagementConfig:
    """Risk management settings"""
    max_leverage: float = 100.0
    max_correlation: float = 0.7
    margin_call_level: float = 50.0  # %
    stop_out_level: float = 20.0  # %
    max_drawdown: float = 0.15  # 15%

class Config:
    """Main configuration class for MetaTrader API applications"""
    
    def __init__(self):
        # API Configuration
        self.api_key = os.environ.get('MT_API_KEY')
        self.session_id = os.environ.get('MT_SESSION_ID')
        self.base_url = os.environ.get('MT_BASE_URL', 'https://metatraderapi.cloud')
        
        # Account Configuration
        self.account_id = os.environ.get('MT_ACCOUNT_ID')
        self.password = os.environ.get('MT_PASSWORD')
        self.server = os.environ.get('MT_SERVER', 'Demo-Server')
        
        # Trading Symbols
        self.major_pairs = [
            'EURUSD', 'GBPUSD', 'USDJPY', 'USDCHF',
            'AUDUSD', 'USDCAD', 'NZDUSD'
        ]
        
        self.minor_pairs = [
            'EURJPY', 'GBPJPY', 'EURGBP', 'EURCHF',
            'GBPCHF', 'AUDCHF', 'AUDNZD'
        ]
        
        self.exotic_pairs = [
            'USDSEK', 'USDNOK', 'USDDKK', 'USDPLN',
            'USDHUF', 'USDCZK', 'USDMXN'
        ]
        
        # Default trading symbols (major pairs only)
        self.default_symbols = self.major_pairs[:4]  # EURUSD, GBPUSD, USDJPY, USDCHF
        
        # Timeframes
        self.timeframes = {
            'M1': '1 Minute',
            'M5': '5 Minutes',
            'M15': '15 Minutes',
            'M30': '30 Minutes',
            'H1': '1 Hour',
            'H4': '4 Hours',
            'D1': '1 Day',
            'W1': '1 Week',
            'MN1': '1 Month'
        }
        
        # Default timeframe for analysis
        self.default_timeframe = 'H1'
        
        # Trading Configuration
        self.trading = TradingConfig()
        
        # Risk Management
        self.risk_management = RiskManagementConfig()
        
        # API Request Settings
        self.request_timeout = 30  # seconds
        self.max_retries = 3
        self.retry_delay = 1  # seconds
        
        # Logging Configuration
        self.log_level = os.environ.get('LOG_LEVEL', 'INFO')
        self.log_file = os.environ.get('LOG_FILE', 'metatrader_api.log')
        
        # Database Configuration (for storing trade history, etc.)
        self.database_url = os.environ.get('DATABASE_URL', 'sqlite:///trading_data.db')
        
        # Notification Settings
        self.notifications = {
            'email_enabled': os.environ.get('EMAIL_NOTIFICATIONS', 'false').lower() == 'true',
            'telegram_enabled': os.environ.get('TELEGRAM_NOTIFICATIONS', 'false').lower() == 'true',
            'telegram_token': os.environ.get('TELEGRAM_BOT_TOKEN'),
            'telegram_chat_id': os.environ.get('TELEGRAM_CHAT_ID'),
            'email_smtp_server': os.environ.get('SMTP_SERVER', 'smtp.gmail.com'),
            'email_smtp_port': int(os.environ.get('SMTP_PORT', '587')),
            'email_username': os.environ.get('EMAIL_USERNAME'),
            'email_password': os.environ.get('EMAIL_PASSWORD'),
            'email_to': os.environ.get('EMAIL_TO')
        }
        
        # Validate configuration
        self._validate_config()
    
    def _validate_config(self):
        """Validate configuration and warn about missing values"""
        required_vars = ['MT_API_KEY']
        missing_vars = []
        
        for var in required_vars:
            if not getattr(self, var.lower().replace('mt_', '')):
                missing_vars.append(var)
        
        if missing_vars:
            logger.warning(f"Missing required environment variables: {', '.join(missing_vars)}")
            logger.warning("Some functionality may not work without these variables")
        
        # Validate trading parameters
        if self.trading.risk_per_trade > 0.1:  # 10%
            logger.warning("Risk per trade is very high (>10%). Consider reducing it.")
        
        if self.trading.max_positions > 10:
            logger.warning("Max positions is very high (>10). Consider reducing it.")
    
    def get_headers(self) -> Dict[str, str]:
        """Get HTTP headers for API requests"""
        return {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
            'User-Agent': 'MetaTrader-API-Python/1.0'
        }
    
    def get_symbols_by_category(self, category: str = 'major') -> List[str]:
        """
        Get trading symbols by category
        
        Args:
            category: 'major', 'minor', 'exotic', or 'all'
            
        Returns:
            List of symbol names
        """
        if category == 'major':
            return self.major_pairs
        elif category == 'minor':
            return self.minor_pairs
        elif category == 'exotic':
            return self.exotic_pairs
        elif category == 'all':
            return self.major_pairs + self.minor_pairs + self.exotic_pairs
        else:
            logger.warning(f"Unknown category '{category}', returning major pairs")
            return self.major_pairs
    
    def get_session_config(self) -> Dict[str, str]:
        """Get session configuration for creating MT5 sessions"""
        return {
            'account_id': self.account_id,
            'password': self.password,
            'server': self.server
        }
    
    def is_trading_enabled(self) -> bool:
        """Check if trading is enabled (has required credentials)"""
        return all([self.api_key, self.account_id, self.password])
    
    def is_notifications_enabled(self) -> bool:
        """Check if any notification method is enabled"""
        return (self.notifications['email_enabled'] or 
                self.notifications['telegram_enabled'])
    
    def get_ma_crossover_config(self) -> Dict[str, Any]:
        """Get configuration for Moving Average Crossover strategy"""
        return {
            'fast_ma_period': 12,
            'slow_ma_period': 26,
            'signal_ma_period': 9,
            'timeframe': self.default_timeframe,
            'symbols': self.default_symbols,
            'risk_per_trade': self.trading.risk_per_trade,
            'stop_loss_atr': self.trading.stop_loss_atr_multiplier,
            'take_profit_atr': self.trading.take_profit_atr_multiplier,
            'max_positions': self.trading.max_positions
        }
    
    def get_rsi_strategy_config(self) -> Dict[str, Any]:
        """Get configuration for RSI strategy"""
        return {
            'rsi_period': 14,
            'oversold_level': 30,
            'overbought_level': 70,
            'timeframe': self.default_timeframe,
            'symbols': self.default_symbols,
            'risk_per_trade': self.trading.risk_per_trade,
            'max_positions': self.trading.max_positions
        }
    
    def get_bollinger_bands_config(self) -> Dict[str, Any]:
        """Get configuration for Bollinger Bands strategy"""
        return {
            'period': 20,
            'deviation': 2.0,
            'timeframe': self.default_timeframe,
            'symbols': self.default_symbols,
            'risk_per_trade': self.trading.risk_per_trade,
            'max_positions': self.trading.max_positions
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary for serialization"""
        return {
            'api_key': '***' if self.api_key else None,  # Hide sensitive data
            'base_url': self.base_url,
            'default_symbols': self.default_symbols,
            'default_timeframe': self.default_timeframe,
            'trading_config': {
                'risk_per_trade': self.trading.risk_per_trade,
                'max_positions': self.trading.max_positions,
                'max_daily_loss': self.trading.max_daily_loss
            },
            'notifications_enabled': self.is_notifications_enabled(),
            'trading_enabled': self.is_trading_enabled()
        }
    
    def __str__(self) -> str:
        """String representation of configuration"""
        config_dict = self.to_dict()
        return f"MetaTrader API Config: {config_dict}"

# Global configuration instance
config = Config()

# Environment setup helper
def setup_environment():
    """
    Setup environment for MetaTrader API usage.
    Call this function at the start of your trading applications.
    """
    # Configure logging
    log_level = getattr(logging, config.log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(config.log_file),
            logging.StreamHandler()
        ]
    )
    
    logger.info("MetaTrader API environment initialized")
    logger.info(f"Base URL: {config.base_url}")
    logger.info(f"Default symbols: {', '.join(config.default_symbols)}")
    logger.info(f"Default timeframe: {config.default_timeframe}")
    
    if not config.is_trading_enabled():
        logger.warning("Trading is not enabled - missing credentials")
    
    return config

# Example usage
if __name__ == "__main__":
    # Setup environment and display configuration
    cfg = setup_environment()
    
    print("\n" + "="*50)
    print("METATRADER API CONFIGURATION")
    print("="*50)
    
    print(f"API Configured: {'✅' if cfg.api_key else '❌'}")
    print(f"Trading Enabled: {'✅' if cfg.is_trading_enabled() else '❌'}")
    print(f"Notifications: {'✅' if cfg.is_notifications_enabled() else '❌'}")
    
    print(f"\nDefault Symbols: {', '.join(cfg.default_symbols)}")
    print(f"Default Timeframe: {cfg.default_timeframe}")
    print(f"Risk per Trade: {cfg.trading.risk_per_trade*100:.1f}%")
    print(f"Max Positions: {cfg.trading.max_positions}")
    
    if not cfg.is_trading_enabled():
        print("\n⚠️  To enable trading, set these environment variables:")
        print("   MT_API_KEY=your_api_key")
        print("   MT_ACCOUNT_ID=your_account_id")
        print("   MT_PASSWORD=your_password")
        print("   MT_SERVER=your_broker_server")
    
    print("\n✅ Configuration loaded successfully!")
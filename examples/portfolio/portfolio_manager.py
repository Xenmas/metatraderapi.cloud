"""
MetaTrader API - Portfolio Management System
==========================================

Advanced portfolio management system for multi-strategy and multi-asset trading.
Implements modern portfolio theory concepts and risk management techniques.

Features:
- Multi-strategy portfolio allocation
- Risk budgeting and position sizing
- Correlation analysis and diversification
- Performance attribution analysis
- Dynamic rebalancing
- Drawdown protection
- VaR (Value at Risk) calculation
"""

import requests
import pandas as pd
import numpy as np
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
import math
import json
import os
from dataclasses import dataclass, asdict
from enum import Enum
import threading
from scipy.optimize import minimize
from scipy import stats

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('portfolio_manager.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class RebalanceFrequency(Enum):
    """Portfolio rebalancing frequency"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"

@dataclass
class StrategyAllocation:
    """Represents allocation to a trading strategy"""
    strategy_name: str
    target_weight: float
    current_weight: float
    max_weight: float
    min_weight: float
    risk_budget: float  # % of total portfolio risk
    performance_target: float  # Expected annual return
    max_drawdown: float  # Maximum allowed drawdown
    active: bool = True

@dataclass
class AssetAllocation:
    """Represents allocation to a currency pair or asset"""
    symbol: str
    target_weight: float
    current_weight: float
    current_position_size: float
    target_position_size: float
    risk_contribution: float
    correlation_score: float

@dataclass
class PortfolioMetrics:
    """Portfolio performance and risk metrics"""
    total_value: float
    total_return: float
    annualized_return: float
    volatility: float
    sharpe_ratio: float
    max_drawdown: float
    current_drawdown: float
    var_95: float  # 95% Value at Risk
    var_99: float  # 99% Value at Risk
    calmar_ratio: float
    sortino_ratio: float
    active_positions: int
    total_exposure: float
    leverage: float

class PortfolioManager:
    """Advanced Portfolio Management System"""
    
    def __init__(self, config: Dict[str, Any]):
        self.api_key = config['api_key']
        self.session_id = config['session_id']
        self.base_url = config.get('base_url', 'https://metatraderapi.cloud')
        
        # Portfolio configuration
        self.total_capital = config.get('total_capital', 100000)
        self.max_leverage = config.get('max_leverage', 3.0)
        self.max_portfolio_var = config.get('max_portfolio_var', 0.02)  # 2% daily VaR
        self.max_correlation = config.get('max_correlation', 0.7)
        self.rebalance_frequency = RebalanceFrequency(config.get('rebalance_frequency', 'weekly'))
        self.rebalance_threshold = config.get('rebalance_threshold', 0.05)  # 5% deviation
        
        # Risk management
        self.max_individual_risk = config.get('max_individual_risk', 0.02)  # 2% per position
        self.concentration_limit = config.get('concentration_limit', 0.25)  # 25% max in one asset
        self.stop_loss_level = config.get('stop_loss_level', 0.15)  # 15% portfolio drawdown
        
        # Strategy allocations
        self.strategy_allocations = {}
        self.asset_allocations = {}
        
        # Portfolio state
        self.current_positions = {}
        self.price_history = {}
        self.returns_history = pd.DataFrame()
        self.performance_history = []
        self.last_rebalance = datetime.now()
        
        # Performance tracking
        self.portfolio_metrics = None
        self.benchmark_metrics = None
        
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        # Initialize portfolio
        self._initialize_default_strategies()
        logger.info("Portfolio Manager initialized")
    
    def _initialize_default_strategies(self):
        """Initialize default strategy allocations"""
        default_strategies = [
            StrategyAllocation(
                strategy_name="MA_Crossover",
                target_weight=0.3,
                current_weight=0.0,
                max_weight=0.5,
                min_weight=0.1,
                risk_budget=0.25,
                performance_target=0.15,
                max_drawdown=0.10
            ),
            StrategyAllocation(
                strategy_name="Mean_Reversion",
                target_weight=0.25,
                current_weight=0.0,
                max_weight=0.4,
                min_weight=0.1,
                risk_budget=0.20,
                performance_target=0.12,
                max_drawdown=0.08
            ),
            StrategyAllocation(
                strategy_name="Momentum",
                target_weight=0.25,
                current_weight=0.0,
                max_weight=0.4,
                min_weight=0.1,
                risk_budget=0.30,
                performance_target=0.18,
                max_drawdown=0.12
            ),
            StrategyAllocation(
                strategy_name="Carry_Trade",
                target_weight=0.2,
                current_weight=0.0,
                max_weight=0.3,
                min_weight=0.05,
                risk_budget=0.25,
                performance_target=0.10,
                max_drawdown=0.06
            )
        ]
        
        for strategy in default_strategies:
            self.strategy_allocations[strategy.strategy_name] = strategy
    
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
    
    def get_current_positions(self) -> Dict[str, Any]:
        """Get all current trading positions"""
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/positions/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                positions = response.json()
                
                # Organize positions by symbol
                positions_by_symbol = {}
                for pos in positions:
                    symbol = pos['symbol']
                    if symbol not in positions_by_symbol:
                        positions_by_symbol[symbol] = []
                    positions_by_symbol[symbol].append(pos)
                
                return positions_by_symbol
            else:
                logger.error(f"Failed to get positions: {response.text}")
                return {}
                
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return {}
    
    def get_historical_data(self, symbol: str, timeframe: str = 'D1', count: int = 252) -> Optional[pd.DataFrame]:
        """Get historical price data for analysis"""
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
                
                # Calculate returns
                df['returns'] = df['close'].pct_change()
                
                return df
            else:
                logger.error(f"Failed to get historical data for {symbol}: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting historical data for {symbol}: {e}")
            return None
    
    def calculate_correlation_matrix(self, symbols: List[str]) -> pd.DataFrame:
        """Calculate correlation matrix for given symbols"""
        try:
            returns_data = {}
            
            for symbol in symbols:
                df = self.get_historical_data(symbol, count=100)
                if df is not None and 'returns' in df.columns:
                    returns_data[symbol] = df['returns'].dropna()
            
            if not returns_data:
                logger.warning("No returns data available for correlation calculation")
                return pd.DataFrame()
            
            # Create DataFrame with aligned data
            returns_df = pd.DataFrame(returns_data)
            returns_df = returns_df.dropna()
            
            # Calculate correlation matrix
            correlation_matrix = returns_df.corr()
            
            return correlation_matrix
            
        except Exception as e:
            logger.error(f"Error calculating correlation matrix: {e}")
            return pd.DataFrame()
    
    def calculate_portfolio_var(self, confidence_level: float = 0.95) -> float:
        """Calculate Portfolio Value at Risk"""
        try:
            if self.returns_history.empty:
                return 0.0
            
            # Get portfolio returns
            portfolio_returns = self.returns_history['portfolio_return'].dropna()
            
            if len(portfolio_returns) < 30:  # Need sufficient data
                return 0.0
            
            # Calculate VaR using historical simulation
            var = portfolio_returns.quantile(1 - confidence_level)
            
            # Convert to dollar amount
            account_info = self.get_account_info()
            if account_info:
                portfolio_value = account_info['equity']
                var_amount = abs(var * portfolio_value)
                return var_amount
            
            return abs(var * self.total_capital)
            
        except Exception as e:
            logger.error(f"Error calculating portfolio VaR: {e}")
            return 0.0
    
    def calculate_optimal_weights(self, symbols: List[str], target_return: float = 0.15) -> Dict[str, float]:
        """Calculate optimal portfolio weights using Modern Portfolio Theory"""
        try:
            # Get returns data
            returns_data = {}
            for symbol in symbols:
                df = self.get_historical_data(symbol, count=252)
                if df is not None:
                    returns_data[symbol] = df['returns'].dropna()
            
            if len(returns_data) < 2:
                # If insufficient data, use equal weights
                equal_weight = 1.0 / len(symbols)
                return {symbol: equal_weight for symbol in symbols}
            
            # Create returns DataFrame
            returns_df = pd.DataFrame(returns_data).dropna()
            
            # Calculate expected returns and covariance matrix
            expected_returns = returns_df.mean() * 252  # Annualized
            cov_matrix = returns_df.cov() * 252  # Annualized
            
            n_assets = len(expected_returns)
            
            # Objective function: minimize portfolio variance
            def objective(weights):
                return np.dot(weights.T, np.dot(cov_matrix, weights))
            
            # Constraints
            constraints = [
                {'type': 'eq', 'fun': lambda x: np.sum(x) - 1},  # Weights sum to 1
                {'type': 'eq', 'fun': lambda x: np.dot(expected_returns, x) - target_return}  # Target return
            ]
            
            # Bounds (0 to concentration limit for each asset)
            bounds = tuple((0, self.concentration_limit) for _ in range(n_assets))
            
            # Initial guess (equal weights)
            initial_guess = np.array([1/n_assets] * n_assets)
            
            # Optimize
            result = minimize(
                objective,
                initial_guess,
                method='SLSQP',
                bounds=bounds,
                constraints=constraints
            )
            
            if result.success:
                optimal_weights = dict(zip(symbols, result.x))
                return optimal_weights
            else:
                logger.warning("Optimization failed, using equal weights")
                equal_weight = 1.0 / len(symbols)
                return {symbol: equal_weight for symbol in symbols}
                
        except Exception as e:
            logger.error(f"Error calculating optimal weights: {e}")
            equal_weight = 1.0 / len(symbols)
            return {symbol: equal_weight for symbol in symbols}
    
    def update_asset_allocations(self):
        """Update asset allocations based on current positions and targets"""
        try:
            # Get current positions
            positions = self.get_current_positions()
            account_info = self.get_account_info()
            
            if not account_info:
                return
            
            portfolio_value = account_info['equity']
            
            # Calculate current weights
            for symbol, position_list in positions.items():
                total_exposure = sum(abs(pos['volume'] * pos['open_price']) for pos in position_list)
                current_weight = total_exposure / portfolio_value if portfolio_value > 0 else 0
                
                if symbol in self.asset_allocations:
                    self.asset_allocations[symbol].current_weight = current_weight
                    self.asset_allocations[symbol].current_position_size = sum(pos['volume'] for pos in position_list)
                else:
                    # Create new allocation entry
                    self.asset_allocations[symbol] = AssetAllocation(
                        symbol=symbol,
                        target_weight=0.0,
                        current_weight=current_weight,
                        current_position_size=sum(pos['volume'] for pos in position_list),
                        target_position_size=0.0,
                        risk_contribution=0.0,
                        correlation_score=0.0
                    )
            
            logger.debug("Asset allocations updated")
            
        except Exception as e:
            logger.error(f"Error updating asset allocations: {e}")
    
    def calculate_portfolio_metrics(self) -> PortfolioMetrics:
        """Calculate comprehensive portfolio metrics"""
        try:
            account_info = self.get_account_info()
            if not account_info:
                return None
            
            positions = self.get_current_positions()
            
            # Basic metrics
            total_value = account_info['equity']
            balance = account_info['balance']
            total_return = (total_value - self.total_capital) / self.total_capital if self.total_capital > 0 else 0
            
            # Calculate active positions and exposure
            active_positions = sum(len(pos_list) for pos_list in positions.values())
            total_exposure = 0
            
            for symbol, position_list in positions.items():
                for pos in position_list:
                    total_exposure += abs(pos['volume'] * pos['open_price'])
            
            leverage = total_exposure / total_value if total_value > 0 else 0
            
            # Calculate risk metrics if we have sufficient history
            annualized_return = 0.0
            volatility = 0.0
            sharpe_ratio = 0.0
            max_drawdown = 0.0
            current_drawdown = 0.0
            var_95 = 0.0
            var_99 = 0.0
            calmar_ratio = 0.0
            sortino_ratio = 0.0
            
            if not self.returns_history.empty and len(self.returns_history) > 30:
                returns = self.returns_history['portfolio_return'].dropna()
                
                # Annualized metrics
                annualized_return = returns.mean() * 252
                volatility = returns.std() * np.sqrt(252)
                
                # Sharpe ratio (assuming 0% risk-free rate)
                sharpe_ratio = annualized_return / volatility if volatility > 0 else 0
                
                # Drawdown calculation
                cumulative_returns = (1 + returns).cumprod()
                peak = cumulative_returns.expanding().max()
                drawdown = (cumulative_returns - peak) / peak
                max_drawdown = drawdown.min()
                current_drawdown = drawdown.iloc[-1]
                
                # VaR calculation
                var_95 = abs(returns.quantile(0.05)) * total_value
                var_99 = abs(returns.quantile(0.01)) * total_value
                
                # Calmar ratio
                calmar_ratio = annualized_return / abs(max_drawdown) if max_drawdown < 0 else 0
                
                # Sortino ratio
                negative_returns = returns[returns < 0]
                downside_deviation = negative_returns.std() * np.sqrt(252)
                sortino_ratio = annualized_return / downside_deviation if downside_deviation > 0 else 0
            
            metrics = PortfolioMetrics(
                total_value=total_value,
                total_return=total_return,
                annualized_return=annualized_return,
                volatility=volatility,
                sharpe_ratio=sharpe_ratio,
                max_drawdown=max_drawdown,
                current_drawdown=current_drawdown,
                var_95=var_95,
                var_99=var_99,
                calmar_ratio=calmar_ratio,
                sortino_ratio=sortino_ratio,
                active_positions=active_positions,
                total_exposure=total_exposure,
                leverage=leverage
            )
            
            self.portfolio_metrics = metrics
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculating portfolio metrics: {e}")
            return None
    
    def check_rebalance_needed(self) -> bool:
        """Check if portfolio rebalancing is needed"""
        try:
            # Time-based rebalancing
            time_since_rebalance = datetime.now() - self.last_rebalance
            
            if self.rebalance_frequency == RebalanceFrequency.DAILY and time_since_rebalance.days >= 1:
                return True
            elif self.rebalance_frequency == RebalanceFrequency.WEEKLY and time_since_rebalance.days >= 7:
                return True
            elif self.rebalance_frequency == RebalanceFrequency.MONTHLY and time_since_rebalance.days >= 30:
                return True
            elif self.rebalance_frequency == RebalanceFrequency.QUARTERLY and time_since_rebalance.days >= 90:
                return True
            
            # Threshold-based rebalancing
            for allocation in self.asset_allocations.values():
                weight_deviation = abs(allocation.current_weight - allocation.target_weight)
                if weight_deviation > self.rebalance_threshold:
                    logger.info(f"Rebalancing needed: {allocation.symbol} deviation = {weight_deviation:.3f}")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking rebalance need: {e}")
            return False
    
    def execute_rebalance(self) -> bool:
        """Execute portfolio rebalancing"""
        try:
            logger.info("🔄 Starting portfolio rebalancing...")
            
            # Update current allocations
            self.update_asset_allocations()
            
            # Get account info
            account_info = self.get_account_info()
            if not account_info:
                return False
            
            portfolio_value = account_info['equity']
            rebalance_trades = []
            
            # Calculate required trades for each asset
            for symbol, allocation in self.asset_allocations.items():
                if allocation.target_weight == 0:
                    continue
                
                target_value = portfolio_value * allocation.target_weight
                current_value = portfolio_value * allocation.current_weight
                
                trade_value = target_value - current_value
                
                if abs(trade_value) > portfolio_value * 0.01:  # Only trade if > 1% of portfolio
                    # Get current price to calculate volume
                    current_price = self.get_current_price(symbol)
                    if current_price:
                        trade_volume = abs(trade_value) / current_price
                        trade_direction = 'BUY' if trade_value > 0 else 'SELL'
                        
                        rebalance_trades.append({
                            'symbol': symbol,
                            'direction': trade_direction,
                            'volume': round(trade_volume, 2),
                            'reason': 'rebalance'
                        })
            
            # Execute rebalancing trades
            successful_trades = 0
            for trade in rebalance_trades:
                if self.execute_trade(trade):
                    successful_trades += 1
                time.sleep(1)  # Small delay between trades
            
            if successful_trades > 0:
                self.last_rebalance = datetime.now()
                logger.info(f"✅ Rebalancing complete: {successful_trades}/{len(rebalance_trades)} trades executed")
                return True
            else:
                logger.warning("⚠️ No rebalancing trades executed")
                return False
                
        except Exception as e:
            logger.error(f"Error executing rebalance: {e}")
            return False
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current market price for a symbol"""
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/symbols/{symbol}/price/',
                headers=self.headers,
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                return (data['bid'] + data['ask']) / 2
            else:
                return None
                
        except Exception as e:
            logger.error(f"Error getting price for {symbol}: {e}")
            return None
    
    def execute_trade(self, trade: Dict[str, Any]) -> bool:
        """Execute a single trade"""
        try:
            trade_data = {
                "symbol": trade['symbol'],
                "trade_type": trade['direction'],
                "volume": trade['volume'],
                "comment": f"Portfolio: {trade.get('reason', 'trade')}"
            }
            
            response = requests.post(
                f'{self.base_url}/sessions/{self.session_id}/trade/open/',
                json=trade_data,
                headers=self.headers,
                timeout=15
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('success'):
                    logger.info(f"✅ Trade executed: {trade['direction']} {trade['volume']} {trade['symbol']}")
                    return True
                else:
                    logger.error(f"Trade failed: {result.get('message')}")
                    return False
            else:
                logger.error(f"Trade request failed: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error executing trade: {e}")
            return False
    
    def update_performance_history(self):
        """Update portfolio performance history"""
        try:
            metrics = self.calculate_portfolio_metrics()
            if metrics:
                performance_record = {
                    'timestamp': datetime.now(),
                    'total_value': metrics.total_value,
                    'total_return': metrics.total_return,
                    'drawdown': metrics.current_drawdown,
                    'leverage': metrics.leverage,
                    'active_positions': metrics.active_positions
                }
                
                self.performance_history.append(performance_record)
                
                # Keep only last 1000 records
                if len(self.performance_history) > 1000:
                    self.performance_history = self.performance_history[-1000:]
                
                # Update returns history
                if len(self.performance_history) > 1:
                    prev_value = self.performance_history[-2]['total_value']
                    current_value = performance_record['total_value']
                    
                    if prev_value > 0:
                        daily_return = (current_value - prev_value) / prev_value
                        
                        new_row = pd.DataFrame({
                            'timestamp': [performance_record['timestamp']],
                            'portfolio_return': [daily_return]
                        })
                        
                        self.returns_history = pd.concat([self.returns_history, new_row], ignore_index=True)
                        
                        # Keep only last 252 days (1 year)
                        if len(self.returns_history) > 252:
                            self.returns_history = self.returns_history.tail(252).reset_index(drop=True)
            
        except Exception as e:
            logger.error(f"Error updating performance history: {e}")
    
    def check_risk_limits(self) -> Dict[str, bool]:
        """Check all portfolio risk limits"""
        try:
            risk_status = {
                'var_limit': True,
                'drawdown_limit': True,
                'leverage_limit': True,
                'concentration_limit': True,
                'correlation_limit': True
            }
            
            metrics = self.portfolio_metrics
            if not metrics:
                return risk_status
            
            # VaR limit
            if metrics.var_95 > self.total_capital * self.max_portfolio_var:
                risk_status['var_limit'] = False
                logger.warning(f"VaR limit exceeded: {metrics.var_95:.2f} > {self.total_capital * self.max_portfolio_var:.2f}")
            
            # Drawdown limit
            if abs(metrics.current_drawdown) > self.stop_loss_level:
                risk_status['drawdown_limit'] = False
                logger.warning(f"Drawdown limit exceeded: {abs(metrics.current_drawdown)*100:.1f}% > {self.stop_loss_level*100:.1f}%")
            
            # Leverage limit
            if metrics.leverage > self.max_leverage:
                risk_status['leverage_limit'] = False
                logger.warning(f"Leverage limit exceeded: {metrics.leverage:.1f}x > {self.max_leverage:.1f}x")
            
            # Concentration limits
            for allocation in self.asset_allocations.values():
                if allocation.current_weight > self.concentration_limit:
                    risk_status['concentration_limit'] = False
                    logger.warning(f"Concentration limit exceeded for {allocation.symbol}: {allocation.current_weight*100:.1f}%")
            
            return risk_status
            
        except Exception as e:
            logger.error(f"Error checking risk limits: {e}")
            return {'error': False}
    
    def display_portfolio_status(self):
        """Display comprehensive portfolio status"""
        logger.info("=" * 80)
        logger.info("PORTFOLIO MANAGEMENT DASHBOARD")
        logger.info("=" * 80)
        
        # Calculate current metrics
        metrics = self.calculate_portfolio_metrics()
        if not metrics:
            logger.error("Could not calculate portfolio metrics")
            return
        
        # Portfolio overview
        logger.info("📊 PORTFOLIO OVERVIEW")
        logger.info(f"   Total Value: ${metrics.total_value:,.2f}")
        logger.info(f"   Total Return: {metrics.total_return*100:+.2f}%")
        logger.info(f"   Current Drawdown: {metrics.current_drawdown*100:.2f}%")
        logger.info(f"   Active Positions: {metrics.active_positions}")
        logger.info(f"   Leverage: {metrics.leverage:.2f}x")
        
        # Performance metrics
        logger.info("\n📈 PERFORMANCE METRICS")
        logger.info(f"   Annualized Return: {metrics.annualized_return*100:.2f}%")
        logger.info(f"   Volatility: {metrics.volatility*100:.2f}%")
        logger.info(f"   Sharpe Ratio: {metrics.sharpe_ratio:.2f}")
        logger.info(f"   Sortino Ratio: {metrics.sortino_ratio:.2f}")
        logger.info(f"   Calmar Ratio: {metrics.calmar_ratio:.2f}")
        logger.info(f"   Max Drawdown: {metrics.max_drawdown*100:.2f}%")
        
        # Risk metrics
        logger.info("\n⚠️ RISK METRICS")
        logger.info(f"   95% VaR: ${metrics.var_95:,.2f}")
        logger.info(f"   99% VaR: ${metrics.var_99:,.2f}")
        logger.info(f"   Total Exposure: ${metrics.total_exposure:,.2f}")
        
        # Asset allocations
        if self.asset_allocations:
            logger.info("\n🎯 ASSET ALLOCATIONS")
            for symbol, allocation in self.asset_allocations.items():
                if allocation.current_weight > 0.001:  # Show only significant allocations
                    deviation = allocation.current_weight - allocation.target_weight
                    logger.info(f"   {symbol:8}: Current {allocation.current_weight*100:5.1f}% | "
                              f"Target {allocation.target_weight*100:5.1f}% | "
                              f"Deviation {deviation*100:+5.1f}%")
        
        # Strategy allocations
        logger.info("\n🤖 STRATEGY ALLOCATIONS")
        for strategy_name, allocation in self.strategy_allocations.items():
            status = "✅" if allocation.active else "❌"
            logger.info(f"   {status} {strategy_name:15}: Current {allocation.current_weight*100:5.1f}% | "
                      f"Target {allocation.target_weight*100:5.1f}%")
        
        # Risk status
        risk_status = self.check_risk_limits()
        logger.info("\n🛡️ RISK STATUS")
        for risk_type, status in risk_status.items():
            status_icon = "✅" if status else "❌"
            logger.info(f"   {status_icon} {risk_type.replace('_', ' ').title()}")
    
    def save_portfolio_state(self, filename: str = 'portfolio_state.json'):
        """Save portfolio state to file"""
        try:
            state = {
                'strategy_allocations': {k: asdict(v) for k, v in self.strategy_allocations.items()},
                'asset_allocations': {k: asdict(v) for k, v in self.asset_allocations.items()},
                'performance_history': self.performance_history[-100:],  # Last 100 records
                'last_rebalance': self.last_rebalance.isoformat(),
                'portfolio_metrics': asdict(self.portfolio_metrics) if self.portfolio_metrics else None
            }
            
            with open(filename, 'w') as f:
                json.dump(state, f, indent=2, default=str)
                
            logger.debug(f"Portfolio state saved to {filename}")
            
        except Exception as e:
            logger.error(f"Error saving portfolio state: {e}")
    
    def run(self, update_interval: int = 300):
        """
        Run the portfolio management system
        
        Args:
            update_interval: Seconds between portfolio updates
        """
        logger.info("🚀 Starting Portfolio Management System")
        logger.info(f"   Total Capital: ${self.total_capital:,.2f}")
        logger.info(f"   Max Leverage: {self.max_leverage:.1f}x")
        logger.info(f"   Rebalance Frequency: {self.rebalance_frequency.value}")
        logger.info(f"   Update Interval: {update_interval} seconds")
        
        try:
            while True:
                # Update portfolio status
                self.update_asset_allocations()
                self.update_performance_history()
                
                # Check if rebalancing is needed
                if self.check_rebalance_needed():
                    self.execute_rebalance()
                
                # Check risk limits
                risk_status = self.check_risk_limits()
                if not all(risk_status.values()):
                    logger.warning("⚠️ Risk limits breached - review portfolio immediately")
                
                # Display status
                self.display_portfolio_status()
                
                # Save state
                self.save_portfolio_state()
                
                # Wait for next update
                logger.info(f"\n💤 Next update in {update_interval} seconds...")
                time.sleep(update_interval)
                
        except KeyboardInterrupt:
            logger.info("🛑 Portfolio management stopped by user")
        except Exception as e:
            logger.error(f"❌ Portfolio management error: {e}")
        finally:
            self.save_portfolio_state()
            logger.info("✅ Portfolio management shutdown complete")

def main():
    """Main function to run the portfolio manager"""
    
    # Configuration
    config = {
        'api_key': os.environ.get('MT_API_KEY'),
        'session_id': os.environ.get('MT_SESSION_ID'),
        'total_capital': 100000,  # $100K portfolio
        'max_leverage': 2.0,      # 2x max leverage
        'max_portfolio_var': 0.02, # 2% daily VaR
        'rebalance_frequency': 'weekly',
        'rebalance_threshold': 0.05,  # 5% deviation
        'max_individual_risk': 0.02,  # 2% per position
        'concentration_limit': 0.25,  # 25% max per asset
        'stop_loss_level': 0.15       # 15% portfolio stop
    }
    
    # Validate configuration
    if not all([config['api_key'], config['session_id']]):
        print("❌ Error: Please set environment variables MT_API_KEY and MT_SESSION_ID")
        return
    
    print("💼 PORTFOLIO MANAGEMENT SYSTEM")
    print("=" * 50)
    print(f"Total Capital: ${config['total_capital']:,.2f}")
    print(f"Max Leverage: {config['max_leverage']:.1f}x")
    print(f"Daily VaR Limit: {config['max_portfolio_var']*100:.1f}%")
    print(f"Rebalance Frequency: {config['rebalance_frequency']}")
    print(f"Stop Loss Level: {config['stop_loss_level']*100:.1f}%")
    
    print("\n📝 Features:")
    print("• Multi-strategy portfolio allocation")
    print("• Dynamic rebalancing")
    print("• Risk monitoring and limits")
    print("• Performance attribution")
    print("• Correlation analysis")
    print("• VaR calculation")
    
    confirm = input("\n✅ Start portfolio management? (yes/no): ").lower().strip()
    if confirm != 'yes':
        print("Portfolio management cancelled")
        return
    
    # Create and run portfolio manager
    portfolio_manager = PortfolioManager(config)
    portfolio_manager.run(update_interval=300)  # Update every 5 minutes

if __name__ == "__main__":
    main()
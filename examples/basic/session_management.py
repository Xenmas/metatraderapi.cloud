"""
MetaTrader API - Session Management Example
==========================================

Demonstrates how to create, manage, and monitor trading sessions
with the MetaTrader API.

Features:
- Session creation and authentication
- Session health monitoring
- Automatic session renewal
- Error handling and recovery
"""

import requests
import time
import logging
from datetime import datetime, timedelta
import os
from typing import Optional, Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SessionManager:
    """Manages MetaTrader API trading sessions"""
    
    def __init__(self, api_key: str, base_url: str = "https://metatraderapi.cloud"):
        self.api_key = api_key
        self.base_url = base_url
        self.session_id = None
        self.session_expires = None
        self.headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }
    
    def create_session(self, account_id: str, password: str, server: str) -> bool:
        """
        Create a new trading session
        
        Args:
            account_id: MT5 account ID
            password: MT5 account password
            server: Broker server name
            
        Returns:
            bool: True if session created successfully
        """
        try:
            session_data = {
                "account_id": account_id,
                "password": password,
                "server": server
            }
            
            response = requests.post(
                f'{self.base_url}/sessions/start/',
                json=session_data,
                headers=self.headers,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                self.session_id = data['session_id']
                self.session_expires = datetime.fromisoformat(
                    data['expires_at'].replace('Z', '+00:00')
                )
                
                logger.info(f"Session created successfully: {self.session_id}")
                logger.info(f"Session expires at: {self.session_expires}")
                return True
            else:
                logger.error(f"Failed to create session: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error creating session: {e}")
            return False
    
    def check_session_status(self) -> Optional[Dict[str, Any]]:
        """
        Check the current session status
        
        Returns:
            dict: Session status information or None if error
        """
        if not self.session_id:
            logger.warning("No active session")
            return None
        
        try:
            response = requests.get(
                f'{self.base_url}/sessions/{self.session_id}/status/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"Failed to get session status: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error checking session status: {e}")
            return None
    
    def refresh_session(self) -> bool:
        """
        Refresh the current session to extend its lifetime
        
        Returns:
            bool: True if session refreshed successfully
        """
        if not self.session_id:
            logger.warning("No active session to refresh")
            return False
        
        try:
            response = requests.post(
                f'{self.base_url}/sessions/{self.session_id}/refresh/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                self.session_expires = datetime.fromisoformat(
                    data['expires_at'].replace('Z', '+00:00')
                )
                logger.info(f"Session refreshed. New expiry: {self.session_expires}")
                return True
            else:
                logger.error(f"Failed to refresh session: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error refreshing session: {e}")
            return False
    
    def close_session(self) -> bool:
        """
        Close the current session
        
        Returns:
            bool: True if session closed successfully
        """
        if not self.session_id:
            logger.warning("No active session to close")
            return False
        
        try:
            response = requests.post(
                f'{self.base_url}/sessions/{self.session_id}/close/',
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"Session closed: {self.session_id}")
                self.session_id = None
                self.session_expires = None
                return True
            else:
                logger.error(f"Failed to close session: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error closing session: {e}")
            return False
    
    def is_session_active(self) -> bool:
        """
        Check if session is active and not expired
        
        Returns:
            bool: True if session is active
        """
        if not self.session_id or not self.session_expires:
            return False
        
        return datetime.now() < self.session_expires.replace(tzinfo=None)
    
    def ensure_session_active(self, account_id: str, password: str, server: str) -> bool:
        """
        Ensure there's an active session, create or refresh as needed
        
        Args:
            account_id: MT5 account ID
            password: MT5 account password
            server: Broker server name
            
        Returns:
            bool: True if session is active
        """
        # Check if session exists and is not expired
        if self.is_session_active():
            # Refresh if expiring within 5 minutes
            time_to_expiry = self.session_expires.replace(tzinfo=None) - datetime.now()
            if time_to_expiry < timedelta(minutes=5):
                logger.info("Session expiring soon, refreshing...")
                if self.refresh_session():
                    return True
                else:
                    # If refresh fails, create new session
                    logger.info("Refresh failed, creating new session...")
                    return self.create_session(account_id, password, server)
            return True
        else:
            # Create new session
            logger.info("No active session, creating new one...")
            return self.create_session(account_id, password, server)
    
    def monitor_session(self, check_interval: int = 60):
        """
        Monitor session health continuously
        
        Args:
            check_interval: Seconds between health checks
        """
        logger.info(f"Starting session monitoring (check every {check_interval}s)")
        
        while True:
            try:
                status = self.check_session_status()
                if status:
                    logger.info(f"Session health: {status.get('status', 'unknown')}")
                    
                    if not status.get('is_active', False):
                        logger.warning("Session is not active!")
                else:
                    logger.warning("Failed to get session status")
                
                time.sleep(check_interval)
                
            except KeyboardInterrupt:
                logger.info("Session monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in session monitoring: {e}")
                time.sleep(check_interval)

def main():
    """Example usage of SessionManager"""
    
    # Get credentials from environment variables
    api_key = os.environ.get('MT_API_KEY')
    account_id = os.environ.get('MT_ACCOUNT_ID')
    password = os.environ.get('MT_PASSWORD')
    server = os.environ.get('MT_SERVER', 'Demo-Server')
    
    if not all([api_key, account_id, password]):
        print("Please set environment variables: MT_API_KEY, MT_ACCOUNT_ID, MT_PASSWORD")
        return
    
    # Create session manager
    session_manager = SessionManager(api_key)
    
    try:
        # Create session
        print("Creating trading session...")
        if session_manager.create_session(account_id, password, server):
            print(f"✅ Session created: {session_manager.session_id}")
            
            # Check session status
            status = session_manager.check_session_status()
            if status:
                print(f"📊 Session status: {status['status']}")
                print(f"🏦 Connected to: {status.get('server', 'Unknown')}")
                print(f"💰 Account balance: ${status.get('balance', 0):,.2f}")
            
            # Keep session alive for demo
            print("\n🔄 Monitoring session for 5 minutes...")
            for i in range(5):
                time.sleep(60)  # Wait 1 minute
                if session_manager.is_session_active():
                    print(f"✅ Session active (minute {i+1})")
                else:
                    print(f"❌ Session expired (minute {i+1})")
                    break
                    
        else:
            print("❌ Failed to create session")
            
    except KeyboardInterrupt:
        print("\n🛑 Interrupted by user")
    finally:
        # Clean up
        if session_manager.session_id:
            print("🔚 Closing session...")
            session_manager.close_session()
            print("✅ Session closed")

if __name__ == "__main__":
    main()
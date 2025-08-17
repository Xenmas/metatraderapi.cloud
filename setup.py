"""
MetaTrader API Python Examples - Setup Script
=============================================

Easy setup and installation script for MetaTrader API Python examples.
This script will help you get started quickly with all the examples and tools.

Usage:
    python setup.py --help
    python setup.py install
    python setup.py configure
    python setup.py test
"""

import os
import sys
import subprocess
import argparse
import json
from pathlib import Path
import shutil

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("❌ Error: Python 3.8 or higher is required")
        print(f"Current version: {sys.version}")
        return False
    
    print(f"✅ Python version: {sys.version.split()[0]}")
    return True

def install_requirements():
    """Install required packages"""
    print("📦 Installing required packages...")
    
    try:
        # Install core requirements
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Core requirements installed successfully")
        
        # Try to install optional packages
        optional_packages = [
            "TA-Lib",  # Technical analysis
            "jupyter",  # Jupyter notebooks
            "matplotlib",  # Plotting
            "seaborn"   # Advanced plotting
        ]
        
        for package in optional_packages:
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", package])
                print(f"✅ Optional package installed: {package}")
            except subprocess.CalledProcessError:
                print(f"⚠️ Could not install optional package: {package}")
        
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing requirements: {e}")
        return False

def create_environment_file():
    """Create .env file from template"""
    env_example = Path(".env.example")
    env_file = Path(".env")
    
    if not env_example.exists():
        print("❌ Error: .env.example file not found")
        return False
    
    if env_file.exists():
        overwrite = input("⚠️ .env file already exists. Overwrite? (y/n): ").lower().strip()
        if overwrite != 'y':
            print("ℹ️ Keeping existing .env file")
            return True
    
    try:
        shutil.copy(env_example, env_file)
        print("✅ Created .env file from template")
        print("📝 Please edit .env file with your actual API credentials")
        return True
        
    except Exception as e:
        print(f"❌ Error creating .env file: {e}")
        return False

def configure_api_credentials():
    """Interactive configuration of API credentials"""
    print("\n🔧 API Configuration")
    print("=" * 40)
    
    # Check if .env exists
    env_file = Path(".env")
    if not env_file.exists():
        create_environment_file()
    
    print("Please provide your MetaTrader API credentials:")
    print("(Leave blank to skip, you can edit .env file manually later)")
    
    api_key = input("API Key: ").strip()
    account_id = input("MT5 Account ID: ").strip()
    password = input("MT5 Password: ").strip()
    server = input("MT5 Server (e.g., Demo-Server): ").strip()
    
    if api_key or account_id or password or server:
        try:
            # Read current .env file
            env_content = ""
            if env_file.exists():
                with open(env_file, 'r') as f:
                    env_content = f.read()
            
            # Update values
            if api_key:
                env_content = update_env_variable(env_content, "MT_API_KEY", api_key)
            if account_id:
                env_content = update_env_variable(env_content, "MT_ACCOUNT_ID", account_id)
            if password:
                env_content = update_env_variable(env_content, "MT_PASSWORD", password)
            if server:
                env_content = update_env_variable(env_content, "MT_SERVER", server)
            
            # Write updated .env file
            with open(env_file, 'w') as f:
                f.write(env_content)
            
            print("✅ Configuration saved to .env file")
            
        except Exception as e:
            print(f"❌ Error saving configuration: {e}")
            return False
    
    return True

def update_env_variable(content: str, key: str, value: str) -> str:
    """Update or add environment variable in content"""
    lines = content.split('\n')
    updated = False
    
    for i, line in enumerate(lines):
        if line.startswith(f"{key}="):
            lines[i] = f"{key}={value}"
            updated = True
            break
    
    if not updated:
        lines.append(f"{key}={value}")
    
    return '\n'.join(lines)

def test_installation():
    """Test the installation"""
    print("\n🧪 Testing Installation")
    print("=" * 40)
    
    # Test imports
    test_packages = [
        ("requests", "HTTP client"),
        ("pandas", "Data analysis"),
        ("numpy", "Numerical computing"),
        ("config", "Configuration module")
    ]
    
    for package, description in test_packages:
        try:
            __import__(package)
            print(f"✅ {description}: {package}")
        except ImportError:
            print(f"❌ {description}: {package} not found")
    
    # Test configuration
    try:
        from config import config
        print(f"✅ Configuration loaded")
        
        if config.api_key:
            print(f"✅ API key configured")
        else:
            print(f"⚠️ API key not configured")
            
    except Exception as e:
        print(f"❌ Configuration error: {e}")
    
    # Test basic functionality
    print("\n🔍 Testing basic functionality...")
    
    try:
        # Test session management import
        from examples.basic.session_management import SessionManager
        print("✅ Session management module")
        
        # Test market data import
        from examples.basic.market_data import MarketDataClient
        print("✅ Market data module")
        
        # Test trading bot import
        from examples.bots.ma_crossover_bot import MovingAverageCrossoverBot
        print("✅ Trading bot modules")
        
        print("\n✅ All tests passed! Ready to start trading.")
        
    except Exception as e:
        print(f"❌ Import error: {e}")
        print("Please check your installation and configuration.")

def create_project_structure():
    """Create additional project directories"""
    directories = [
        "data",
        "logs",
        "backups",
        "notebooks"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✅ Created directory: {directory}")
    
    # Create .gitignore if it doesn't exist
    gitignore_content = """
# Environment variables
.env

# Python cache
__pycache__/
*.pyc
*.pyo
*.pyd
.Python

# Virtual environment
venv/
env/

# Logs
*.log
logs/

# Data files
data/
backups/

# Jupyter notebooks checkpoints
.ipynb_checkpoints/

# IDE files
.vscode/
.idea/

# OS files
.DS_Store
Thumbs.db
"""
    
    gitignore_file = Path(".gitignore")
    if not gitignore_file.exists():
        with open(gitignore_file, 'w') as f:
            f.write(gitignore_content.strip())
        print("✅ Created .gitignore file")

def show_usage_examples():
    """Show usage examples"""
    print("\n📚 Usage Examples")
    print("=" * 40)
    
    examples = [
        {
            "title": "1. Basic Session Management",
            "command": "python examples/basic/session_management.py",
            "description": "Create and manage MT5 trading sessions"
        },
        {
            "title": "2. Market Data Analysis",
            "command": "python examples/basic/market_data.py",
            "description": "Get real-time and historical market data"
        },
        {
            "title": "3. Moving Average Bot",
            "command": "python examples/bots/ma_crossover_bot.py",
            "description": "Run automated MA crossover trading strategy"
        },
        {
            "title": "4. Advanced Scalping Bot",
            "command": "python examples/advanced/scalping_bot.py",
            "description": "High-frequency scalping trading bot"
        },
        {
            "title": "5. Grid Trading System",
            "command": "python examples/advanced/grid_trading_bot.py",
            "description": "Grid trading with multiple strategies"
        },
        {
            "title": "6. Portfolio Management",
            "command": "python examples/portfolio/portfolio_manager.py",
            "description": "Multi-strategy portfolio management"
        }
    ]
    
    for example in examples:
        print(f"\n{example['title']}")
        print(f"  Command: {example['command']}")
        print(f"  Description: {example['description']}")
    
    print("\n💡 Tips:")
    print("• Make sure to configure your .env file with valid credentials")
    print("• Start with basic examples before running advanced bots")
    print("• Use demo accounts for testing")
    print("• Check logs/ directory for detailed execution logs")

def main():
    """Main setup function"""
    parser = argparse.ArgumentParser(description="MetaTrader API Python Examples Setup")
    parser.add_argument("command", nargs="?", choices=["install", "configure", "test", "examples"], 
                       default="install", help="Setup command to run")
    parser.add_argument("--full", action="store_true", help="Full installation including optional packages")
    
    args = parser.parse_args()
    
    print("🚀 MetaTrader API Python Examples Setup")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    if args.command == "install":
        print("\n📦 Installation")
        print("-" * 20)
        
        # Create project structure
        create_project_structure()
        
        # Install requirements
        if not install_requirements():
            sys.exit(1)
        
        # Create environment file
        if not create_environment_file():
            sys.exit(1)
        
        print("\n✅ Installation complete!")
        print("\nNext steps:")
        print("1. Edit .env file with your API credentials")
        print("2. Run: python setup.py configure")
        print("3. Run: python setup.py test")
        
    elif args.command == "configure":
        print("\n🔧 Configuration")
        print("-" * 20)
        configure_api_credentials()
        
    elif args.command == "test":
        print("\n🧪 Testing")
        print("-" * 20)
        test_installation()
        
    elif args.command == "examples":
        show_usage_examples()
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
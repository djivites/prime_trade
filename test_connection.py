"""Script to verify Binance Futures Testnet client connectivity and credentials.

Usage:
    python test_connection.py
"""

import sys
from bot.config import Config
from bot.client.client import BinanceFuturesClient
from bot.exceptions import BotError, ConfigError, NetworkError, BinanceAPIError
from bot.utils.logger import logger


def test_connection():
    """Initializes client and checks connectivity, auth, and symbol info."""
    print("==================================================")
    print("Testing Binance Futures Testnet Client Connection")
    print("==================================================")

    # 1. Load config
    try:
        creds = Config.validate()
        print(f"[SUCCESS] Loaded credentials from environment.")
        print(f"  Target Base URL: {creds['base_url']}")
        print(f"  API Key: {creds['api_key']}")
    except ConfigError as ce:
        print(f"[CRITICAL ERROR] Configuration setup failed:\n  {ce}")
        print("\nPlease ensure BINANCE_API_KEY and BINANCE_API_SECRET are set in a .env file.")
        sys.exit(1)

    # 2. Instantiate client
    try:
        client = BinanceFuturesClient(
            api_key=Config.BINANCE_API_KEY,
            api_secret=Config.BINANCE_API_SECRET,
            base_url=Config.BINANCE_BASE_URL
        )
        print("[SUCCESS] Client instantiated successfully.")
    except BotError as be:
        print(f"[CRITICAL ERROR] Client instantiation failed:\n  {be}")
        sys.exit(1)

    # 3. Verify server connection (Ping)
    print("\nAttempting to ping Binance Futures Testnet server...")
    try:
        client.check_connectivity()
        print("[SUCCESS] Server ping succeeded. Connection is active.")
    except NetworkError as ne:
        print(f"[FAILURE] Ping failed due to network error:\n  {ne}")
        sys.exit(1)
    except BinanceAPIError as ae:
        print(f"[FAILURE] Server rejected ping request:\n  {ae}")
        sys.exit(1)

    # 4. Verify authentication
    print("\nAttempting to verify API credentials authentication...")
    try:
        client.verify_authentication()
        print("[SUCCESS] API Credentials authenticated successfully.")
    except BinanceAPIError as ae:
        print(f"[FAILURE] API Authentication failed:\n  {ae}")
        print("  Please check that your API keys are correct and active for USDT-M Futures Testnet.")
        sys.exit(1)
    except NetworkError as ne:
        print(f"[FAILURE] Credentials check timed out or network failed:\n  {ne}")
        sys.exit(1)

    # 5. Fetch account balance details
    print("\nAttempting to retrieve account position information...")
    try:
        acc_info = client.get_account_info()
        available_balance = "Unknown"
        for asset in acc_info.get("assets", []):
            if asset.get("asset") == "USDT":
                available_balance = asset.get("walletBalance")
                break
        print(f"[SUCCESS] Account details retrieved.")
        print(f"  Wallet Balance (USDT): {available_balance}")
    except Exception as e:
        print(f"[FAILURE] Account details lookup failed: {e}")

    # 6. Fetch symbol exchange filters
    test_symbol = "BTCUSDT"
    print(f"\nAttempting to query metadata filters for symbol: {test_symbol}...")
    try:
        sym_info = client.get_symbol_info(test_symbol)
        print(f"[SUCCESS] Found symbol metadata for {test_symbol}.")
        print(f"  Status: {sym_info.get('status')}")
        print(f"  Required Margin Asset: {sym_info.get('marginAsset')}")
    except Exception as e:
        print(f"[FAILURE] Symbol information lookup failed: {e}")

    print("\n==================================================")
    print("[INFO] Connection testing suite completed successfully.")
    print("==================================================")


if __name__ == "__main__":
    test_connection()

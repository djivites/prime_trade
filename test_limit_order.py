"""Script to verify placing a Limit order on Binance Futures Testnet.

Usage:
    python test_limit_order.py
"""

import sys
from bot.config import Config
from bot.client.client import BinanceFuturesClient
from bot.services.orders import OrderService
from bot.exceptions import (
    ConfigError,
    ValidationError,
    InvalidSymbolError,
    InsufficientBalanceError,
    BinanceAPIError,
    NetworkError,
    BotError
)


def run_limit_order_test():
    """Validates configuration, creates a client, and places a test LIMIT order."""
    print("==================================================")
    print("Testing Binance Futures Testnet Limit Order")
    print("==================================================")

    # 1. Load config
    try:
        Config.validate()
        print("[SUCCESS] Credentials verified.")
    except ConfigError as ce:
        print(f"[CRITICAL ERROR] Configuration loading failed: {ce}")
        print("Please check your .env file credentials setup.")
        sys.exit(1)

    # 2. Setup Client and Order Service
    try:
        client = BinanceFuturesClient(
            api_key=Config.BINANCE_API_KEY,
            api_secret=Config.BINANCE_API_SECRET,
            base_url=Config.BINANCE_BASE_URL
        )
        # Verify connectivity before ordering
        client.check_connectivity()
        client.verify_authentication()
        
        order_service = OrderService(client=client)
        print("[SUCCESS] API connection established and authenticated.")
    except (NetworkError, BinanceAPIError, BotError) as e:
        print(f"[CRITICAL ERROR] Client setup/connection failed: {e}")
        sys.exit(1)

    # 3. Define limit order parameters
    # Place it far from current market to prevent immediate execution if desired
    symbol = "BTCUSDT"
    side = "BUY"
    quantity = "0.001"
    price = "50000.00"  # Set to a safe, low value
    time_in_force = "GTC"

    print(f"\nAttempting to place LIMIT {side} order for {quantity} {symbol} at price {price} ({time_in_force})...")

    # 4. Place order
    try:
        response = order_service.place_limit_order(
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            time_in_force=time_in_force
        )
        
        # 5. Print standardized response
        print("\n==================================================")
        print("                 ORDER EXECUTED                  ")
        print("==================================================")
        print(f"  Order ID:             {response.order_id}")
        print(f"  Client Order ID:      {response.client_order_id}")
        print(f"  Symbol:               {response.symbol}")
        print(f"  Side:                 {response.side}")
        print(f"  Order Type:           {response.order_type}")
        print(f"  Status:               {response.status}")
        print(f"  Quantity Requested:   {response.quantity}")
        print(f"  Limit Price Set:      {response.price}")
        print(f"  Cumulative Filled:    {response.cumulative_filled_qty}")
        print(f"  Average Fill Price:   {response.average_price}")
        print(f"  Time in Force:        {response.time_in_force}")
        print(f"  Transaction Time:     {response.transaction_time}")
        print("==================================================")
        print("[SUCCESS] Limit order completed successfully.")

    except ValidationError as ve:
        print(f"\n[VALIDATION FAILED] Parameter check failed: {ve}")
    except InvalidSymbolError as se:
        print(f"\n[ORDER REJECTED] Symbol is not supported or is invalid: {se}")
    except InsufficientBalanceError as ib:
        print(f"\n[ORDER REJECTED] Insufficient margin balance: {ib}")
    except BinanceAPIError as ae:
        print(f"\n[API REJECTION] Binance rejected the order request: {ae}")
    except NetworkError as ne:
        print(f"\n[NETWORK FAILURE] Request timed out or network failed: {ne}")
    except BotError as be:
        print(f"\n[EXECUTION ERROR] General error occurred during execution: {be}")


if __name__ == "__main__":
    run_limit_order_test()

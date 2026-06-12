"""Binance Futures client wrapper using python-binance.

This module exposes a clean interface to check connectivity, verify API key
credentials, and retrieve account/exchange data from the Binance Futures Testnet.
"""

from decimal import Decimal
from typing import Dict, Any, Optional
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

from bot.exceptions import BotError, ConfigError, NetworkError, BinanceAPIError, ValidationError
from bot.utils.logger import logger


class BinanceFuturesClient:
    """Wrapper around python-binance Client configured for Binance Futures Testnet."""

    def __init__(self, api_key: str, api_secret: str, base_url: Optional[str] = None) -> None:
        """Initializes python-binance Client and configures URLs for Testnet.

        :param api_key: Binance API Key
        :param api_secret: Binance API Secret
        :param base_url: Optional base URL override (e.g. for Testnet endpoints)
        """
        if not api_key:
            raise ConfigError("API Key is empty or not provided.")
        if not api_secret:
            raise ConfigError("API Secret is empty or not provided.")

        self.api_key = api_key
        self.api_secret = api_secret

        logger.info("Initializing Binance Futures Client...")
        try:
            # Instantiate Client without auto-pinging or global credentials test
            self._client = Client(self.api_key, self.api_secret)

            # Route Futures endpoints to Testnet URLs
            if base_url:
                self._client.FUTURES_URL = f"{base_url.rstrip('/')}/fapi"
            else:
                self._client.FUTURES_URL = "https://testnet.binancefuture.com/fapi"

            logger.info(f"Binance Futures Client successfully initialized. FUTURES_URL set to: {self._client.FUTURES_URL}")
        except Exception as e:
            logger.critical(f"Failed to instantiate python-binance Client: {e}")
            raise BotError(f"Client instantiation failed: {e}")

    def check_connectivity(self) -> bool:
        """Checks connection to the Binance Futures Testnet server.

        :return: True if the connection succeeds.
        :raises NetworkError: If a connection error or timeout occurs.
        :raises BinanceAPIError: If the server returns an API exception.
        """
        logger.debug("Checking server connectivity via ping...")
        try:
            self._client.futures_ping()
            logger.debug("Ping succeeded.")
            self.sync_clock()
            return True
        except BinanceRequestException as e:
            logger.error(f"Network issue during ping: {e.message}")
            raise NetworkError(f"Ping failed due to network error: {e.message}")
        except BinanceAPIException as e:
            logger.error(f"API error during ping: {e.message} (HTTP {e.status_code}, API {e.code})")
            raise BinanceAPIError(e.message, status_code=e.status_code, api_code=e.code)
        except Exception as e:
            logger.error(f"Unexpected connection failure: {e}")
            raise NetworkError(f"Ping failed with unexpected error: {e}")

    def sync_clock(self) -> int:
        """Synchronizes client clock with Binance Futures server time to avoid timestamp errors.

        :return: Calculated offset in milliseconds.
        """
        logger.debug("Synchronizing server clock drift...")
        try:
            server_time = self._client.futures_time()
            server_time_ms = server_time.get("serverTime")
            if server_time_ms:
                import time
                local_time_ms = int(time.time() * 1000)
                drift = server_time_ms - local_time_ms
                self._client.timestamp_offset = drift
                logger.info(f"Server clock synchronized. Offset: {drift} ms")
                return drift
            return 0
        except Exception as e:
            logger.warning(f"Could not synchronize server clock drift: {e}. Proceeding with default offset.")
            return 0

    def verify_authentication(self) -> bool:
        """Verifies if the API Key and API Secret are valid by hitting a signed endpoint.

        :return: True if validation succeeds.
        :raises NetworkError: If a network timeout or connection issues occur.
        :raises BinanceAPIError: If the API credentials verification fails.
        """
        logger.debug("Verifying API key authentication...")
        try:
            # We query account balances as a lightweight signed request to verify keys
            self._client.futures_account_balance()
            logger.info("API key authentication verified successfully.")
            return True
        except BinanceRequestException as e:
            logger.error(f"Network issue during authentication: {e.message}")
            raise NetworkError(f"Authentication check failed due to network error: {e.message}")
        except BinanceAPIException as e:
            logger.error(f"API credentials verification failed: {e.message} (API Code: {e.code})")
            raise BinanceAPIError(
                f"API Authentication failed: {e.message}",
                status_code=e.status_code,
                api_code=e.code
            )
        except Exception as e:
            logger.error(f"Unexpected authentication failure: {e}")
            raise BotError(f"Authentication check failed with unexpected error: {e}")

    def get_account_info(self) -> Dict[str, Any]:
        """Retrieves account details (positions, balances, assets) for USDT-M Futures.

        :return: Account information dictionary.
        :raises NetworkError: For network connection timeouts.
        :raises BinanceAPIError: If Binance returns an API error.
        """
        logger.info("Requesting account information details...")
        try:
            response: Dict[str, Any] = self._client.futures_account()
            logger.debug("Account information retrieved successfully.")
            return response
        except BinanceRequestException as e:
            logger.error(f"Network issue during account info request: {e.message}")
            raise NetworkError(f"Failed to fetch account info due to network error: {e.message}")
        except BinanceAPIException as e:
            logger.error(f"API error during account info request: {e.message} (Code: {e.code})")
            raise BinanceAPIError(e.message, status_code=e.status_code, api_code=e.code)
        except Exception as e:
            logger.error(f"Unexpected failure fetching account info: {e}")
            raise BotError(f"Failed to fetch account info: {e}")

    def get_symbol_info(self, symbol: str) -> Dict[str, Any]:
        """Fetches exchange information for a specific trading pair.

        :param symbol: Trading pair symbol (e.g. 'BTCUSDT')
        :return: Symbol metadata dictionary containing limits, rules, and states.
        :raises ValidationError: If the symbol is not supported by the platform.
        :raises NetworkError: For network connection timeouts.
        :raises BinanceAPIError: If Binance returns an API error.
        """
        clean_symbol = symbol.strip().upper()
        logger.info(f"Requesting exchange information for symbol: {clean_symbol}")
        try:
            exchange_info = self._client.futures_exchange_info()
            symbols_list = exchange_info.get("symbols", [])
            
            for sym_data in symbols_list:
                if sym_data.get("symbol") == clean_symbol:
                    logger.debug(f"Exchange info found for symbol: {clean_symbol}")
                    return sym_data
                    
            logger.warning(f"Symbol '{clean_symbol}' not found in exchange information.")
            raise ValidationError(f"Symbol '{clean_symbol}' is not valid or supported on Binance Futures.")
        except BinanceRequestException as e:
            logger.error(f"Network issue fetching exchange info: {e.message}")
            raise NetworkError(f"Failed to fetch exchange info due to network error: {e.message}")
        except BinanceAPIException as e:
            logger.error(f"API error fetching exchange info: {e.message} (Code: {e.code})")
            raise BinanceAPIError(e.message, status_code=e.status_code, api_code=e.code)
        except ValidationError:
            raise
        except Exception as e:
            logger.error(f"Unexpected failure fetching exchange info: {e}")
            raise BotError(f"Failed to fetch symbol info: {e}")

    def create_futures_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        time_in_force: Optional[str] = None
    ) -> Dict[str, Any]:
        """Places an order on Binance Futures.

        :param symbol: Trading pair (e.g. BTCUSDT)
        :param side: BUY or SELL
        :param order_type: LIMIT or MARKET
        :param quantity: Order size
        :param price: Execution price (required for LIMIT)
        :param time_in_force: GTC/IOC/FOK (for LIMIT)
        :return: Raw API response dictionary.
        :raises NetworkError: For network connection timeouts.
        :raises BinanceAPIError: If Binance returns an API error.
        """
        logger.info(f"Submitting {order_type} {side} order for {quantity} {symbol}...")
        try:
            params: Dict[str, Any] = {
                "symbol": symbol,
                "side": side,
                "type": order_type,
                "quantity": str(quantity)
            }
            if order_type == "LIMIT":
                if not price:
                    raise ValueError("Price is required for LIMIT orders.")
                params["price"] = str(price)
                if time_in_force:
                    params["timeInForce"] = time_in_force

            response: Dict[str, Any] = self._client.futures_create_order(**params)
            logger.info(f"Order successfully submitted. Order ID: {response.get('orderId')}")
            return response
        except BinanceRequestException as e:
            logger.error(f"Network issue placing order: {e.message}")
            raise NetworkError(f"Order placement failed due to network error: {e.message}")
        except BinanceAPIException as e:
            logger.error(f"API error placing order: {e.message} (HTTP {e.status_code}, API {e.code})")
            raise BinanceAPIError(e.message, status_code=e.status_code, api_code=e.code)
        except Exception as e:
            logger.error(f"Unexpected failure placing order: {e}")
            raise BotError(f"Order placement failed with unexpected error: {e}")

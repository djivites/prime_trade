"""Order service coordination layer.

Orchestrates input validation, logs order transactions, triggers REST order executions
via the BinanceFuturesClient, and parses returns into standard dataclass schemas.
"""

from decimal import Decimal, InvalidOperation
from typing import Optional
from bot.client.client import BinanceFuturesClient
from bot.exceptions import (
    ValidationError,
    InvalidSymbolError,
    InsufficientBalanceError,
    BinanceAPIError,
    NetworkError,
    BotError
)
from bot.models.order_models import OrderRequest, OrderResponse
from bot.utils.logger import logger
from bot.utils.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price
)


class OrderService:
    """Orchestrator for managing Binance Futures order lifecycles and validations."""

    def __init__(self, client: BinanceFuturesClient) -> None:
        """Initializes the service with a pre-configured Binance client.

        :param client: Custom Binance client wrapper
        """
        self.client = client

    def place_market_order(self, symbol: str, side: str, quantity: str) -> OrderResponse:
        """Validates parameters and executes a Market Order.

        :param symbol: Trading pair (e.g. 'BTCUSDT')
        :param side: 'BUY' or 'SELL'
        :param quantity: Asset quantity
        :return: Standardized OrderResponse object
        """
        logger.info(f"Initiating MARKET order placement process. Symbol: {symbol}, Side: {side}, Qty: {quantity}")
        
        try:
            # 1. Validation Logic (raises ValidationError / InvalidSymbolError)
            valid_symbol = validate_symbol(symbol)
            valid_side = validate_side(side)
            valid_qty = validate_quantity(quantity)
            
            # Verify symbol exists on exchange (optional check but good practice)
            # This triggers an active exchange info query to make sure symbol is live
            self.client.get_symbol_info(valid_symbol)

            # Build Request Data Model
            req = OrderRequest(
                symbol=valid_symbol,
                side=valid_side,
                order_type="MARKET",
                quantity=valid_qty
            )
            
            logger.info(f"Order validated. Submitting MARKET order request: {req}")

            # 2. API Call (raises NetworkError / BinanceAPIError)
            raw_response = self.client.create_futures_order(
                symbol=req.symbol,
                side=req.side,
                order_type=req.order_type,
                quantity=req.quantity
            )

            # 3. Parse and Return Standardized Output
            return self._parse_response(raw_response)

        except (ValidationError, BinanceAPIError, NetworkError) as e:
            # Re-raise standard/custom mapped domain exceptions
            self._handle_order_exception(e)
            raise
        except Exception as e:
            logger.error(f"Unexpected error occurred placing market order: {e}")
            raise BotError(f"Market order placement failed: {e}")

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: str,
        price: str,
        time_in_force: str = "GTC"
    ) -> OrderResponse:
        """Validates parameters and executes a Limit Order.

        :param symbol: Trading pair (e.g. 'BTCUSDT')
        :param side: 'BUY' or 'SELL'
        :param quantity: Asset quantity
        :param price: Execution price
        :param time_in_force: 'GTC', 'IOC', 'FOK' (default: 'GTC')
        :return: Standardized OrderResponse object
        """
        logger.info(
            f"Initiating LIMIT order placement process. Symbol: {symbol}, "
            f"Side: {side}, Qty: {quantity}, Price: {price}, TIF: {time_in_force}"
        )

        try:
            # 1. Validation Logic
            valid_symbol = validate_symbol(symbol)
            valid_side = validate_side(side)
            valid_qty = validate_quantity(quantity)
            valid_price = validate_price(price, "LIMIT")
            
            if not valid_price:
                raise ValidationError("Validated price returned empty for LIMIT order.")

            if time_in_force.upper() not in ("GTC", "IOC", "FOK"):
                raise ValidationError(f"Invalid timeInForce policy: '{time_in_force}'. Must be GTC, IOC, or FOK.")

            # Verify symbol exists
            self.client.get_symbol_info(valid_symbol)

            # Build Request Data Model
            req = OrderRequest(
                symbol=valid_symbol,
                side=valid_side,
                order_type="LIMIT",
                quantity=valid_qty,
                price=valid_price,
                time_in_force=time_in_force.upper()
            )

            logger.info(f"Order validated. Submitting LIMIT order request: {req}")

            # 2. API Call
            raw_response = self.client.create_futures_order(
                symbol=req.symbol,
                side=req.side,
                order_type=req.order_type,
                quantity=req.quantity,
                price=req.price,
                time_in_force=req.time_in_force
            )

            # 3. Parse and Return Standardized Output
            return self._parse_response(raw_response)

        except (ValidationError, BinanceAPIError, NetworkError) as e:
            self._handle_order_exception(e)
            raise
        except Exception as e:
            logger.error(f"Unexpected error occurred placing limit order: {e}")
            raise BotError(f"Limit order placement failed: {e}")

    def _parse_response(self, response: dict) -> OrderResponse:
        """Extracts and parses raw Binance dictionary returns into OrderResponse.

        :param response: Raw dict returned from the Client wrapper.
        :return: Decoupled OrderResponse model.
        """
        logger.debug(f"Parsing raw Binance response: {response}")
        try:
            # Read and parse decimals safely from string formats
            orig_qty = Decimal(response.get("origQty", "0"))
            price = Decimal(response.get("price", "0"))
            cum_qty = Decimal(response.get("cumQty", "0"))
            avg_price = Decimal(response.get("avgPrice", "0"))

            order_response = OrderResponse(
                order_id=int(response["orderId"]),
                client_order_id=str(response["clientOrderId"]),
                symbol=str(response["symbol"]),
                side=str(response["side"]),
                order_type=str(response["type"]),
                quantity=orig_qty,
                price=price,
                status=str(response["status"]),
                time_in_force=str(response.get("timeInForce", "GTC")),
                cumulative_filled_qty=cum_qty,
                average_price=avg_price,
                transaction_time=int(response.get("updateTime", 0))
            )
            logger.info(f"Successfully parsed OrderResponse. ID: {order_response.order_id}, Status: {order_response.status}")
            return order_response
        except (KeyError, ValueError, InvalidOperation) as e:
            logger.error(f"Failed parsing response schema. Payload: {response}. Error: {e}")
            raise BotError(f"Response serialization failed due to corrupt payload format: {e}")

    def _handle_order_exception(self, exc: Exception) -> None:
        """Inspects exceptions and logs specific failures (e.g. margin, symbol mismatch).

        :param exc: The caught API, Network, or Validation exception.
        """
        if isinstance(exc, BinanceAPIError):
            # Inspect API code errors for custom mapped exceptions
            # -2019: Insufficient margin, -2027: Insufficient balance
            if exc.api_code in (-2019, -2027) or "margin" in str(exc).lower() or "balance" in str(exc).lower():
                logger.error(f"Order execution rejected due to INSUFFICIENT BALANCE: {exc}")
                raise InsufficientBalanceError(f"Insufficient funds to place order: {exc}")
            
            # -1121: Invalid symbol on endpoint calls
            if exc.api_code == -1121:
                logger.error(f"Order execution rejected due to INVALID SYMBOL: {exc}")
                raise InvalidSymbolError(f"Invalid trading pair symbol: {exc}")

            logger.error(f"Binance API returned execution failure: {exc}")
        elif isinstance(exc, ValidationError):
            logger.error(f"Order execution blocked by validation validation: {exc}")
        elif isinstance(exc, NetworkError):
            logger.error(f"Order execution interrupted by network failure: {exc}")

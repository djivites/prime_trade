"""Input validation module.

Handles parsing and validation of CLI inputs such as symbols, sides,
quantities, prices, and order types. Used to ensure correct payloads
before sending requests to the Binance API.
"""

import re
from decimal import Decimal, InvalidOperation
from typing import Optional
from bot.exceptions import ValidationError, InvalidSymbolError


def validate_symbol(symbol: str) -> str:
    """Validates the trading symbol format (e.g., BTCUSDT).

    Binance symbols are alphanumeric uppercase strings.
    """
    if not symbol:
        raise ValidationError("Symbol cannot be empty.")
    
    clean_symbol = symbol.strip().upper()
    # Typical futures symbols are alphanumeric, e.g. BTCUSDT, 1000LUNCUSDT
    if not re.match(r"^[A-Z0-9-]{2,20}$", clean_symbol):
        raise InvalidSymbolError(
            f"Invalid symbol format: '{symbol}'. Must be alphanumeric and 2-20 characters."
        )
    return clean_symbol


def validate_side(side: str) -> str:
    """Validates the order side (BUY or SELL)."""
    if not side:
        raise ValidationError("Order side cannot be empty.")
    
    clean_side = side.strip().upper()
    if clean_side not in ("BUY", "SELL"):
        raise ValidationError(
            f"Invalid order side: '{side}'. Must be 'BUY' or 'SELL'."
        )
    return clean_side


def validate_order_type(order_type: str) -> str:
    """Validates the order type (LIMIT or MARKET)."""
    if not order_type:
        raise ValidationError("Order type cannot be empty.")
    
    clean_type = order_type.strip().upper()
    if clean_type not in ("LIMIT", "MARKET"):
        raise ValidationError(
            f"Invalid order type: '{order_type}'. Must be 'LIMIT' or 'MARKET'."
        )
    return clean_type


def validate_quantity(quantity_str: str) -> Decimal:
    """Validates that quantity is a positive Decimal."""
    if not quantity_str:
        raise ValidationError("Quantity cannot be empty.")
    
    try:
        qty = Decimal(str(quantity_str).strip())
    except (InvalidOperation, ValueError):
        raise ValidationError(f"Invalid quantity format: '{quantity_str}'. Must be a number.")
    
    if qty <= 0:
        raise ValidationError(f"Quantity must be greater than zero. Provided: {qty}")
    return qty


def validate_price(price_str: Optional[str], order_type: str) -> Optional[Decimal]:
    """Validates price if order type is LIMIT.

    Price must be positive Decimal for LIMIT. Should be empty or ignored for MARKET.
    """
    clean_type = order_type.strip().upper()
    
    if clean_type == "LIMIT":
        if not price_str:
            raise ValidationError("Price is required for LIMIT orders.")
        
        try:
            price = Decimal(str(price_str).strip())
        except (InvalidOperation, ValueError):
            raise ValidationError(f"Invalid price format: '{price_str}'. Must be a number.")
        
        if price <= 0:
            raise ValidationError(f"Price must be greater than zero. Provided: {price}")
        return price
    
    else:  # MARKET order
        if price_str is not None and str(price_str).strip() != "":
            # Log warning or ignore price
            pass
        return None

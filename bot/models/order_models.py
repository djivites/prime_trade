"""Request and Response Dataclasses for Order Management.

These models standardize order placement inputs and outputs, decoupling
the application business logic from raw Binance API dictionary payloads.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass(frozen=True)
class OrderRequest:
    """Standardized representation of a request to place an order."""
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Optional[Decimal] = None
    time_in_force: str = "GTC"


@dataclass(frozen=True)
class OrderResponse:
    """Standardized representation of an executed order response."""
    order_id: int
    client_order_id: str
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal
    status: str
    time_in_force: str
    cumulative_filled_qty: Decimal
    average_price: Decimal
    transaction_time: int  # Timestamp in milliseconds

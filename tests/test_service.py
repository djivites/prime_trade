import pytest
from unittest.mock import patch, MagicMock
from decimal import Decimal
from bot.services.orders import OrderService
from bot.exceptions import (
    ValidationError,
    BinanceAPIError,
    InsufficientBalanceError,
    InvalidSymbolError,
    NetworkError,
    BotError
)


@pytest.fixture
def clean_config():
    with patch("bot.config.Config.BINANCE_API_KEY", "dummy_key"), \
         patch("bot.config.Config.BINANCE_API_SECRET", "dummy_secret"):
        yield


def test_order_mapping_limit(clean_config):
    mock_client = MagicMock()
    mock_client.create_futures_order.return_value = {
        "orderId": 12345678,
        "clientOrderId": "abcde123",
        "symbol": "BTCUSDT",
        "side": "BUY",
        "type": "LIMIT",
        "status": "NEW",
        "origQty": "0.005",
        "price": "69000.00",
        "cumQty": "0.000",
        "avgPrice": "0.00",
        "timeInForce": "GTC",
        "updateTime": 1690000000000
    }
    
    service = OrderService(client=mock_client)
    res = service.place_limit_order("BTCUSDT", "BUY", "0.005", "69000")
    
    assert res.order_id == 12345678
    assert res.quantity == Decimal("0.005")
    assert res.price == Decimal("69000.00")
    assert res.status == "NEW"
    mock_client.get_symbol_info.assert_called_once_with("BTCUSDT")


def test_order_mapping_market(clean_config):
    mock_client = MagicMock()
    mock_client.create_futures_order.return_value = {
        "orderId": 87654321,
        "clientOrderId": "market123",
        "symbol": "BTCUSDT",
        "side": "SELL",
        "type": "MARKET",
        "status": "FILLED",
        "origQty": "0.01",
        "price": "0.00",
        "cumQty": "0.01",
        "avgPrice": "68500.50",
        "timeInForce": "GTC",
        "updateTime": 1690000000000
    }
    
    service = OrderService(client=mock_client)
    res = service.place_market_order("BTCUSDT", "SELL", "0.01")
    
    assert res.order_id == 87654321
    assert res.quantity == Decimal("0.01")
    assert res.average_price == Decimal("68500.50")
    assert res.status == "FILLED"


def test_insufficient_balance_error_mapping(clean_config):
    mock_client = MagicMock()
    # Mock BinanceAPIException trigger mapped as BinanceAPIError in client layer
    api_err = BinanceAPIError("Margin is insufficient.", api_code=-2019)
    mock_client.create_futures_order.side_effect = api_err

    service = OrderService(client=mock_client)
    with pytest.raises(InsufficientBalanceError) as exc_info:
        service.place_market_order("BTCUSDT", "BUY", "0.1")
    assert "Insufficient funds to place order" in str(exc_info.value)


def test_invalid_symbol_error_mapping(clean_config):
    mock_client = MagicMock()
    api_err = BinanceAPIError("Invalid symbol.", api_code=-1121)
    mock_client.create_futures_order.side_effect = api_err

    service = OrderService(client=mock_client)
    with pytest.raises(InvalidSymbolError) as exc_info:
        service.place_market_order("XYZUSDT", "BUY", "0.1")
    assert "Invalid trading pair symbol" in str(exc_info.value)


def test_validation_failure_handling(clean_config):
    mock_client = MagicMock()
    service = OrderService(client=mock_client)

    # Empty symbol validation check
    with pytest.raises(ValidationError):
        service.place_market_order("", "BUY", "0.1")

    # Invalid side check
    with pytest.raises(ValidationError):
        service.place_market_order("BTCUSDT", "HOLD", "0.1")

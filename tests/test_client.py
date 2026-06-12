import pytest
from unittest.mock import MagicMock, patch
from decimal import Decimal
from binance.exceptions import BinanceAPIException, BinanceRequestException
from bot.client.client import BinanceFuturesClient
from bot.exceptions import NetworkError, BinanceAPIError, ValidationError, ConfigError, BotError


@pytest.fixture
def client_instance():
    # Instantiate with dummy keys for mock testing
    return BinanceFuturesClient(
        api_key="test_api_key",
        api_secret="test_api_secret",
        base_url="https://testnet.binancefuture.com"
    )


def test_client_init_missing_keys():
    with pytest.raises(ConfigError):
        BinanceFuturesClient(api_key="", api_secret="secret")
    with pytest.raises(ConfigError):
        BinanceFuturesClient(api_key="key", api_secret="")


def test_client_init_base_url():
    c = BinanceFuturesClient(api_key="key", api_secret="secret", base_url="https://custom-url.com")
    assert c._client.FUTURES_URL == "https://custom-url.com/fapi"


def test_sync_clock_success(client_instance):
    mock_futures_time = MagicMock(return_value={"serverTime": 1700000000000})
    client_instance._client.futures_time = mock_futures_time

    with patch("time.time", return_value=1699999990.0):  # 1699999990000 ms
        drift = client_instance.sync_clock()
        assert drift == 10000
        assert client_instance._client.timestamp_offset == 10000
    mock_futures_time.assert_called_once()


def test_sync_clock_failure(client_instance):
    mock_futures_time = MagicMock(side_effect=Exception("API Error"))
    client_instance._client.futures_time = mock_futures_time

    drift = client_instance.sync_clock()
    assert drift == 0


def test_check_connectivity_success(client_instance):
    client_instance._client.futures_ping = MagicMock()
    client_instance.sync_clock = MagicMock(return_value=50)

    assert client_instance.check_connectivity() is True
    client_instance._client.futures_ping.assert_called_once()
    client_instance.sync_clock.assert_called_once()


def test_check_connectivity_network_error(client_instance):
    client_instance._client.futures_ping = MagicMock(side_effect=BinanceRequestException("Network disconnect"))
    
    with pytest.raises(NetworkError) as exc_info:
        client_instance.check_connectivity()
    assert "Ping failed due to network error" in str(exc_info.value)


def test_check_connectivity_api_error(client_instance):
    response_mock = MagicMock()
    response_mock.json.return_value = {"code": -1000, "msg": "Internal error"}
    api_exc = BinanceAPIException(response_mock, 500, "Internal error")
    
    client_instance._client.futures_ping = MagicMock(side_effect=api_exc)
    
    with pytest.raises(BinanceAPIError) as exc_info:
        client_instance.check_connectivity()
    assert exc_info.value.status_code == 500
    assert exc_info.value.api_code == -1000


def test_verify_authentication_success(client_instance):
    client_instance._client.futures_account_balance = MagicMock(return_value=[])
    
    assert client_instance.verify_authentication() is True
    client_instance._client.futures_account_balance.assert_called_once()


def test_verify_authentication_failure(client_instance):
    response_mock = MagicMock()
    response_mock.json.return_value = {"code": -2008, "msg": "Invalid API-key"}
    api_exc = BinanceAPIException(response_mock, 401, "Invalid API-key")
    client_instance._client.futures_account_balance = MagicMock(side_effect=api_exc)

    with pytest.raises(BinanceAPIError) as exc_info:
        client_instance.verify_authentication()
    assert "API Authentication failed" in str(exc_info.value)
    assert exc_info.value.api_code == -2008


def test_get_account_info_success(client_instance):
    dummy_info = {"assets": [{"asset": "USDT", "walletBalance": "100.0"}]}
    client_instance._client.futures_account = MagicMock(return_value=dummy_info)

    res = client_instance.get_account_info()
    assert res == dummy_info
    client_instance._client.futures_account.assert_called_once()


def test_get_symbol_info_success(client_instance):
    dummy_exchange_info = {
        "symbols": [
            {"symbol": "BTCUSDT", "status": "TRADING"},
            {"symbol": "ETHUSDT", "status": "TRADING"}
        ]
    }
    client_instance._client.futures_exchange_info = MagicMock(return_value=dummy_exchange_info)

    res = client_instance.get_symbol_info("BTCUSDT")
    assert res["symbol"] == "BTCUSDT"
    assert res["status"] == "TRADING"

    res_lower = client_instance.get_symbol_info("ethusdt")
    assert res_lower["symbol"] == "ETHUSDT"


def test_get_symbol_info_not_found(client_instance):
    dummy_exchange_info = {"symbols": [{"symbol": "BTCUSDT"}]}
    client_instance._client.futures_exchange_info = MagicMock(return_value=dummy_exchange_info)

    with pytest.raises(ValidationError) as exc_info:
        client_instance.get_symbol_info("INVALIDPAIR")
    assert "is not valid or supported" in str(exc_info.value)


def test_create_futures_order_market(client_instance):
    dummy_response = {"orderId": 111, "status": "FILLED", "type": "MARKET"}
    client_instance._client.futures_create_order = MagicMock(return_value=dummy_response)

    res = client_instance.create_futures_order(
        symbol="BTCUSDT",
        side="BUY",
        order_type="MARKET",
        quantity=Decimal("0.005")
    )
    assert res == dummy_response
    client_instance._client.futures_create_order.assert_called_once_with(
        symbol="BTCUSDT",
        side="BUY",
        type="MARKET",
        quantity="0.005"
    )


def test_create_futures_order_limit(client_instance):
    dummy_response = {"orderId": 222, "status": "NEW", "type": "LIMIT"}
    client_instance._client.futures_create_order = MagicMock(return_value=dummy_response)

    res = client_instance.create_futures_order(
        symbol="BTCUSDT",
        side="SELL",
        order_type="LIMIT",
        quantity=Decimal("0.002"),
        price=Decimal("69000.00"),
        time_in_force="GTC"
    )
    assert res == dummy_response
    client_instance._client.futures_create_order.assert_called_once_with(
        symbol="BTCUSDT",
        side="SELL",
        type="LIMIT",
        quantity="0.002",
        price="69000.00",
        time_in_force="GTC"
    )


def test_create_futures_order_missing_price_limit(client_instance):
    with pytest.raises(ValueError) as exc_info:
        client_instance.create_futures_order(
            symbol="BTCUSDT",
            side="BUY",
            order_type="LIMIT",
            quantity=Decimal("0.002")
        )
    assert "Price is required for LIMIT orders" in str(exc_info.value)

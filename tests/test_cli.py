from typer.testing import CliRunner
from unittest.mock import patch, MagicMock
from decimal import Decimal
from bot.cli import app
from bot.models.order_models import OrderResponse

runner = CliRunner()


def test_cli_help():
    """Verifies that the CLI help option operates successfully."""
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "Binance Futures Testnet (USDT-M) Trading Bot CLI" in result.output
    assert "place-order" in result.output
    assert "account-info" in result.output
    assert "symbol-info" in result.output


def test_cli_place_order_validation_failure():
    """Verifies that order validations trigger failures on negative inputs."""
    result = runner.invoke(
        app,
        ["place-order", "--symbol", "BTCUSDT", "--side", "BUY", "--type", "MARKET", "--quantity", "-0.001"]
    )
    assert result.exit_code == 1
    assert "Validation Error" in result.output
    assert "Quantity must be greater than zero" in result.output


def test_cli_place_order_missing_price_on_limit():
    """Verifies price constraint validation rules for limit order inputs."""
    result = runner.invoke(
        app,
        ["place-order", "--symbol", "BTCUSDT", "--side", "BUY", "--type", "LIMIT", "--quantity", "0.001"]
    )
    assert result.exit_code == 1
    assert "Validation Error" in result.output
    assert "Price is required for LIMIT orders" in result.output


@patch("bot.cli.get_client_and_service")
def test_cli_symbol_info_success(mock_get):
    """Verifies that symbol-info resolves and prints metadata filters."""
    mock_client = MagicMock()
    mock_client.get_symbol_info.return_value = {
        "symbol": "BTCUSDT",
        "status": "TRADING",
        "marginAsset": "USDT",
        "baseAsset": "BTC",
        "quoteAsset": "USDT",
        "contractType": "PERPETUAL",
        "underlyingType": "DEBT",
        "filters": [
            {
                "filterType": "PRICE_FILTER",
                "minPrice": "1000.00",
                "maxPrice": "300000.00",
                "tickSize": "0.10"
            },
            {
                "filterType": "LOT_SIZE",
                "minQty": "0.001",
                "maxQty": "1000.00",
                "stepSize": "0.001"
            }
        ]
    }
    mock_get.return_value = (mock_client, MagicMock())

    result = runner.invoke(app, ["symbol-info", "--symbol", "BTCUSDT"])
    assert result.exit_code == 0
    assert "Exchange Info: BTCUSDT" in result.output
    assert "PERPETUAL" in result.output
    assert "Min Price Limit" in result.output
    assert "1000.00" in result.output


@patch("bot.cli.get_client_and_service")
def test_cli_place_market_order_success(mock_get):
    """Verifies a successful market order placement from the CLI."""
    mock_client = MagicMock()
    mock_service = MagicMock()
    mock_get.return_value = (mock_client, mock_service)
    
    mock_service.place_market_order.return_value = OrderResponse(
        order_id=284917502,
        client_order_id="api_j2h9b1a0",
        symbol="BTCUSDT",
        side="BUY",
        order_type="MARKET",
        quantity=Decimal("0.001"),
        price=Decimal("0.0"),
        status="FILLED",
        time_in_force="GTC",
        cumulative_filled_qty=Decimal("0.001"),
        average_price=Decimal("69124.50"),
        transaction_time=1794285700000
    )
    
    # Run with confirmation bypassed (-y)
    result = runner.invoke(
        app,
        ["place-order", "--symbol", "BTCUSDT", "--side", "BUY", "--type", "MARKET", "--quantity", "0.001", "-y"]
    )
    
    assert result.exit_code == 0
    assert "ORDER PLACED SUCCESSFULLY" in result.output
    assert "284917502" in result.output
    assert "FILLED" in result.output
    assert "69124.50" in result.output
    mock_service.place_market_order.assert_called_once_with(
        symbol="BTCUSDT",
        side="BUY",
        quantity="0.001"
    )


@patch("bot.cli.get_client_and_service")
def test_cli_place_limit_order_success(mock_get):
    """Verifies a successful limit order placement from the CLI."""
    mock_client = MagicMock()
    mock_service = MagicMock()
    mock_get.return_value = (mock_client, mock_service)
    
    mock_service.place_limit_order.return_value = OrderResponse(
        order_id=284917503,
        client_order_id="api_u9h1b7a2d3",
        symbol="BTCUSDT",
        side="SELL",
        order_type="LIMIT",
        quantity=Decimal("0.002"),
        price=Decimal("68500.00"),
        status="NEW",
        time_in_force="GTC",
        cumulative_filled_qty=Decimal("0.0"),
        average_price=Decimal("0.0"),
        transaction_time=1794285750000
    )
    
    # Run with confirmation bypassed (-y)
    result = runner.invoke(
        app,
        ["place-order", "--symbol", "BTCUSDT", "--side", "SELL", "--type", "LIMIT", "--quantity", "0.002", "--price", "68500", "-y"]
    )
    
    assert result.exit_code == 0
    assert "ORDER PLACED SUCCESSFULLY" in result.output
    assert "284917503" in result.output
    assert "NEW" in result.output
    mock_service.place_limit_order.assert_called_once_with(
        symbol="BTCUSDT",
        side="SELL",
        quantity="0.002",
        price="68500"
    )


@patch("bot.cli.get_client_and_service")
def test_cli_account_info_success(mock_get):
    """Verifies that the account-info CLI command prints tables correctly."""
    mock_client = MagicMock()
    mock_service = MagicMock()
    mock_get.return_value = (mock_client, mock_service)
    
    mock_client.get_account_info.return_value = {
        "assets": [
            {"asset": "USDT", "walletBalance": "500.25", "availableBalance": "450.00", "marginBalance": "500.25"},
            {"asset": "BTC", "walletBalance": "0.0", "availableBalance": "0.0", "marginBalance": "0.0"}
        ],
        "positions": [
            {"symbol": "BTCUSDT", "positionAmt": "0.005", "entryPrice": "68000.00", "unrealizedProfit": "12.50"}
        ]
    }
    
    result = runner.invoke(app, ["account-info"])
    
    assert result.exit_code == 0
    assert "Wallet Asset Balances" in result.output
    assert "USDT" in result.output
    assert "500.25" in result.output
    assert "Open Active Positions" in result.output
    assert "BTCUSDT" in result.output
    assert "+12.5000" in result.output

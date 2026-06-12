import pytest
from decimal import Decimal
from bot.exceptions import ValidationError
from bot.utils.validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price
)


def test_validate_symbol():
    assert validate_symbol("btcusdt") == "BTCUSDT"
    assert validate_symbol("BTCUSDT") == "BTCUSDT"
    assert validate_symbol("1000shibusdt") == "1000SHIBUSDT"
    
    with pytest.raises(ValidationError):
        validate_symbol("")
    with pytest.raises(ValidationError):
        validate_symbol("A")  # too short
    with pytest.raises(ValidationError):
        validate_symbol("BTC/USDT")  # invalid char
    with pytest.raises(ValidationError):
        validate_symbol("BTC_USDT")  # invalid char


def test_validate_side():
    assert validate_side("buy") == "BUY"
    assert validate_side("SELL") == "SELL"
    assert validate_side("  buy  ") == "BUY"
    
    with pytest.raises(ValidationError):
        validate_side("HOLD")
    with pytest.raises(ValidationError):
        validate_side("")


def test_validate_order_type():
    assert validate_order_type("limit") == "LIMIT"
    assert validate_order_type("MARKET") == "MARKET"
    
    with pytest.raises(ValidationError):
        validate_order_type("STOP_LOSS")
    with pytest.raises(ValidationError):
        validate_order_type("")


def test_validate_quantity():
    assert validate_quantity("0.001") == Decimal("0.001")
    assert validate_quantity(" 10 ") == Decimal("10")
    
    with pytest.raises(ValidationError):
        validate_quantity("0")
    with pytest.raises(ValidationError):
        validate_quantity("-0.5")
    with pytest.raises(ValidationError):
        validate_quantity("abc")


def test_validate_price():
    # Price required for LIMIT
    assert validate_price("68000.50", "LIMIT") == Decimal("68000.50")
    
    with pytest.raises(ValidationError):
        validate_price("", "LIMIT")
    with pytest.raises(ValidationError):
        validate_price("0", "LIMIT")
    with pytest.raises(ValidationError):
        validate_price("-100", "LIMIT")
    with pytest.raises(ValidationError):
        validate_price("abc", "LIMIT")
        
    # Price ignored/returned None for MARKET
    assert validate_price(None, "MARKET") is None
    assert validate_price("123", "MARKET") is None

class BotError(Exception):
    """Base exception class for all errors in the trading bot."""
    pass


class ConfigError(BotError):
    """Exception raised for missing or invalid configuration settings."""
    pass


class ValidationError(BotError):
    """Exception raised for invalid CLI inputs or business logic violations."""
    pass


class InvalidSymbolError(ValidationError):
    """Exception raised when a symbol is not supported or is invalid on Binance."""
    pass


class InsufficientBalanceError(BotError):
    """Exception raised when there is not enough margin/balance to execute an order."""
    pass


class NetworkError(BotError):
    """Exception raised for network failure, timeouts, or connection issues."""
    pass


class BinanceAPIError(BotError):
    """Exception raised for errors returned by the Binance API."""
    def __init__(self, message: str, status_code: int = None, api_code: int = None):
        super().__init__(message)
        self.status_code = status_code
        self.api_code = api_code

    def __str__(self):
        code_str = f" (API Code: {self.api_code})" if self.api_code is not None else ""
        status_str = f" [HTTP {self.status_code}]" if self.status_code is not None else ""
        return f"{super().__str__()}{code_str}{status_str}"

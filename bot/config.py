import os
from dotenv import load_dotenv
from bot.exceptions import ConfigError

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration container."""
    
    # Credentials
    BINANCE_API_KEY = os.getenv("BINANCE_API_KEY", "").strip()
    BINANCE_API_SECRET = os.getenv("BINANCE_API_SECRET", "").strip()
    
    # Endpoints
    # Default to Binance Futures Testnet REST URL
    BINANCE_BASE_URL = os.getenv(
        "BINANCE_BASE_URL", "https://testnet.binancefuture.com"
    ).strip().rstrip("/")

    @classmethod
    def validate(cls):
        """Validates that credentials are populated."""
        if not cls.BINANCE_API_KEY:
            raise ConfigError(
                "BINANCE_API_KEY is not set. Please set it in your environment or .env file."
            )
        if not cls.BINANCE_API_SECRET:
            raise ConfigError(
                "BINANCE_API_SECRET is not set. Please set it in your environment or .env file."
            )
        
        # Obfuscated credentials for safe debug logging
        masked_key = (
            cls.BINANCE_API_KEY[:6] + "..." + cls.BINANCE_API_KEY[-6:]
            if len(cls.BINANCE_API_KEY) > 12
            else "..."
        )
        return {
            "base_url": cls.BINANCE_BASE_URL,
            "api_key": masked_key,
        }

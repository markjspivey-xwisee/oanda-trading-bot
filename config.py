"""Configuration management for the OANDA Trading Bot."""

import os
from dataclasses import dataclass, field
from typing import List, Optional

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


@dataclass
class OANDAConfig:
    """OANDA API configuration."""

    api_key: str = field(default_factory=lambda: os.getenv("OANDA_API_KEY", ""))
    account_id: str = field(default_factory=lambda: os.getenv("OANDA_ACCOUNT_ID", ""))
    environment: str = field(
        default_factory=lambda: os.getenv("OANDA_ENVIRONMENT", "practice")
    )

    def validate(self) -> None:
        """Validate that required credentials are present."""
        if not self.api_key:
            raise ValueError("OANDA_API_KEY environment variable is required")
        if not self.account_id:
            raise ValueError("OANDA_ACCOUNT_ID environment variable is required")
        if self.environment not in ("practice", "live"):
            raise ValueError("OANDA_ENVIRONMENT must be 'practice' or 'live'")


@dataclass
class TradingConfig:
    """Trading parameters configuration."""

    instruments: List[str] = field(default_factory=lambda: ["EUR_USD"])
    units: int = 1000  # Position size (mini lot)
    ma_period: int = 20  # Moving average period
    rsi_period: int = 14  # RSI period
    rsi_overbought: float = 70.0  # RSI overbought threshold
    rsi_oversold: float = 30.0  # RSI oversold threshold
    stop_loss_pips: Optional[float] = 20.0  # Stop loss in pips
    take_profit_pips: Optional[float] = 40.0  # Take profit in pips
    max_spread_pips: float = 3.0  # Maximum spread to allow trading
    rate_limit_delay: float = 0.5  # Delay between API calls in seconds


@dataclass
class LoggingConfig:
    """Logging configuration."""

    level: str = "INFO"
    log_to_file: bool = True
    log_dir: str = "logs"


@dataclass
class BotConfig:
    """Main bot configuration combining all settings."""

    oanda: OANDAConfig = field(default_factory=OANDAConfig)
    trading: TradingConfig = field(default_factory=TradingConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)

    def validate(self) -> None:
        """Validate all configuration settings."""
        self.oanda.validate()


def load_config() -> BotConfig:
    """Load and return the bot configuration.

    Returns:
        BotConfig instance with all settings loaded

    Raises:
        ValueError: If required configuration is missing
    """
    config = BotConfig()
    config.validate()
    return config

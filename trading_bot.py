"""Basic OANDA Trading Bot - Price streaming only."""

import signal
import sys
from datetime import datetime
from typing import List, Optional

from oandapyV20 import API
from oandapyV20.endpoints.pricing import PricingStream
from oandapyV20.exceptions import V20Error

from config import load_config, BotConfig
from logger import setup_logger


class TradingBot:
    """Basic trading bot for streaming real-time forex prices."""

    def __init__(self, config: Optional[BotConfig] = None):
        """Initialize the trading bot.

        Args:
            config: Bot configuration. If None, loads from environment.
        """
        self.config = config or load_config()
        self.logger = setup_logger(
            name="price_streamer",
            log_to_file=self.config.logging.log_to_file,
            log_dir=self.config.logging.log_dir
        )
        self._running = True

        # Initialize API connection
        self.api = API(
            access_token=self.config.oanda.api_key,
            environment=self.config.oanda.environment
        )

        self.logger.info(
            f"TradingBot initialized (environment: {self.config.oanda.environment})"
        )

    def stop(self) -> None:
        """Stop the bot gracefully."""
        self._running = False
        self.logger.info("Shutdown signal received")

    def stream_prices(self, instruments: Optional[List[str]] = None) -> None:
        """Stream real-time forex prices.

        Args:
            instruments: List of instruments to stream. Defaults to config instruments.
        """
        if instruments is None:
            instruments = self.config.trading.instruments

        params = {"instruments": ",".join(instruments)}
        pricing = PricingStream(
            accountID=self.config.oanda.account_id, params=params
        )

        self.logger.info(f"Starting price stream for: {instruments}")

        try:
            for price in self.api.request(pricing):
                if not self._running:
                    self.logger.info("Stopping price stream")
                    break

                if price["type"] == "PRICE":
                    instrument = price["instrument"]
                    bid = price["bids"][0]["price"]
                    ask = price["asks"][0]["price"]
                    spread = float(ask) - float(bid)

                    self.logger.info(
                        f"{instrument} | Bid: {bid} | Ask: {ask} | "
                        f"Spread: {spread:.5f}"
                    )

        except V20Error as e:
            self.logger.error(f"OANDA API error: {e}")
        except Exception as e:
            self.logger.exception(f"Unexpected error: {e}")


def main() -> None:
    """Main entry point for the price streaming bot."""
    bot = None

    def signal_handler(signum, frame):
        """Handle shutdown signals."""
        if bot:
            bot.stop()
        sys.exit(0)

    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        bot = TradingBot()
        bot.stream_prices()
    except ValueError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Failed to initialize bot: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

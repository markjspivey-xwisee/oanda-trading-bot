"""Enhanced OANDA Trading Bot with automated trading strategies."""

import signal
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from oandapyV20 import API
from oandapyV20.endpoints.pricing import PricingStream
from oandapyV20.endpoints.orders import OrderCreate
from oandapyV20.endpoints.positions import OpenPositions
from oandapyV20.exceptions import V20Error

from config import load_config, BotConfig
from logger import setup_logger


@dataclass
class Trade:
    """Represents a trade execution."""

    timestamp: datetime
    instrument: str
    side: str  # BUY or SELL
    units: int
    price: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    order_id: Optional[str] = None


@dataclass
class TradeHistory:
    """Tracks trade history and performance metrics."""

    trades: List[Trade] = field(default_factory=list)

    def add_trade(self, trade: Trade) -> None:
        """Add a trade to history."""
        self.trades.append(trade)

    def get_total_trades(self) -> int:
        """Get total number of trades."""
        return len(self.trades)

    def get_buy_count(self) -> int:
        """Get number of buy trades."""
        return sum(1 for t in self.trades if t.side == "BUY")

    def get_sell_count(self) -> int:
        """Get number of sell trades."""
        return sum(1 for t in self.trades if t.side == "SELL")

    def get_summary(self) -> Dict:
        """Get trade summary statistics."""
        return {
            "total_trades": self.get_total_trades(),
            "buy_trades": self.get_buy_count(),
            "sell_trades": self.get_sell_count(),
        }


class EnhancedTradingBot:
    """Enhanced trading bot with MA crossover strategy and risk management."""

    # Pip value for common pairs (for stop-loss/take-profit calculation)
    PIP_VALUES = {
        "EUR_USD": 0.0001,
        "GBP_USD": 0.0001,
        "USD_JPY": 0.01,
        "USD_CHF": 0.0001,
        "AUD_USD": 0.0001,
        "NZD_USD": 0.0001,
        "USD_CAD": 0.0001,
    }

    def __init__(self, config: Optional[BotConfig] = None):
        """Initialize the enhanced trading bot.

        Args:
            config: Bot configuration. If None, loads from environment.
        """
        self.config = config or load_config()
        self.logger = setup_logger(
            name="enhanced_bot",
            log_to_file=self.config.logging.log_to_file,
            log_dir=self.config.logging.log_dir,
        )
        self._running = True

        # Initialize API connection
        self.api = API(
            access_token=self.config.oanda.api_key,
            environment=self.config.oanda.environment,
        )

        # Price history for MA calculation
        self.price_history: Dict[str, List[float]] = {
            inst: [] for inst in self.config.trading.instruments
        }

        # Trade history tracking
        self.trade_history = TradeHistory()

        self.logger.info(
            f"EnhancedTradingBot initialized "
            f"(environment: {self.config.oanda.environment}, "
            f"instruments: {self.config.trading.instruments})"
        )

    def stop(self) -> None:
        """Stop the bot gracefully."""
        self._running = False
        self.logger.info("Shutdown signal received")
        self._log_session_summary()

    def _log_session_summary(self) -> None:
        """Log trading session summary."""
        summary = self.trade_history.get_summary()
        self.logger.info("=" * 50)
        self.logger.info("SESSION SUMMARY")
        self.logger.info(f"Total trades: {summary['total_trades']}")
        self.logger.info(f"Buy trades: {summary['buy_trades']}")
        self.logger.info(f"Sell trades: {summary['sell_trades']}")
        self.logger.info("=" * 50)

    def get_pip_value(self, instrument: str) -> float:
        """Get pip value for an instrument.

        Args:
            instrument: Trading instrument (e.g., EUR_USD)

        Returns:
            Pip value for the instrument
        """
        return self.PIP_VALUES.get(instrument, 0.0001)

    def get_open_positions(self) -> Dict:
        """Get current open positions.

        Returns:
            Dictionary containing open positions
        """
        try:
            r = OpenPositions(accountID=self.config.oanda.account_id)
            return self.api.request(r)
        except V20Error as e:
            self.logger.error(f"Error getting positions: {e}")
            return {"positions": []}
        except Exception as e:
            self.logger.exception(f"Unexpected error getting positions: {e}")
            return {"positions": []}

    def place_order(
        self,
        instrument: str,
        units: int,
        price: float,
        stop_loss_pips: Optional[float] = None,
        take_profit_pips: Optional[float] = None,
    ) -> Optional[str]:
        """Place a market order with optional stop-loss and take-profit.

        Args:
            instrument: Trading instrument
            units: Number of units (positive for buy, negative for sell)
            price: Current price (for calculating SL/TP levels)
            stop_loss_pips: Stop loss distance in pips
            take_profit_pips: Take profit distance in pips

        Returns:
            Order ID if successful, None otherwise
        """
        pip_value = self.get_pip_value(instrument)
        is_buy = units > 0

        order_data: Dict = {
            "type": "MARKET",
            "instrument": instrument,
            "units": str(units),
            "timeInForce": "FOK",
            "positionFill": "DEFAULT",
        }

        # Calculate stop-loss price
        if stop_loss_pips:
            sl_distance = stop_loss_pips * pip_value
            sl_price = price - sl_distance if is_buy else price + sl_distance
            order_data["stopLossOnFill"] = {
                "price": f"{sl_price:.5f}",
                "timeInForce": "GTC",
            }

        # Calculate take-profit price
        if take_profit_pips:
            tp_distance = take_profit_pips * pip_value
            tp_price = price + tp_distance if is_buy else price - tp_distance
            order_data["takeProfitOnFill"] = {
                "price": f"{tp_price:.5f}",
                "timeInForce": "GTC",
            }

        data = {"order": order_data}

        try:
            r = OrderCreate(accountID=self.config.oanda.account_id, data=data)
            response = self.api.request(r)

            order_id = response.get("orderFillTransaction", {}).get("id")
            side = "BUY" if is_buy else "SELL"

            self.logger.info(
                f"ORDER EXECUTED | {side} {abs(units)} {instrument} @ {price:.5f}"
            )

            if stop_loss_pips:
                self.logger.info(f"  Stop Loss: {sl_price:.5f} ({stop_loss_pips} pips)")
            if take_profit_pips:
                self.logger.info(
                    f"  Take Profit: {tp_price:.5f} ({take_profit_pips} pips)"
                )

            # Record trade in history
            trade = Trade(
                timestamp=datetime.now(),
                instrument=instrument,
                side=side,
                units=abs(units),
                price=price,
                stop_loss=sl_price if stop_loss_pips else None,
                take_profit=tp_price if take_profit_pips else None,
                order_id=order_id,
            )
            self.trade_history.add_trade(trade)

            return order_id

        except V20Error as e:
            self.logger.error(f"Order failed: {e}")
            return None
        except Exception as e:
            self.logger.exception(f"Unexpected error placing order: {e}")
            return None

    def calculate_ma_signal(self, instrument: str, price: float) -> str:
        """Calculate trading signal using Moving Average crossover strategy.

        Args:
            instrument: Trading instrument
            price: Current price

        Returns:
            Signal: 'BUY', 'SELL', or 'HOLD'
        """
        history = self.price_history[instrument]
        ma_period = self.config.trading.ma_period

        history.append(price)

        # Keep only the necessary history
        if len(history) > ma_period + 1:
            history.pop(0)

        # Need at least ma_period + 1 prices to detect crossover
        if len(history) < ma_period + 1:
            return "HOLD"

        # Calculate current MA
        current_ma = sum(history[-ma_period:]) / ma_period

        # Calculate previous MA
        previous_ma = sum(history[-ma_period - 1 : -1]) / ma_period

        current_price = history[-1]
        previous_price = history[-2]

        # BUY: price crosses above MA
        if current_price > current_ma and previous_price <= previous_ma:
            return "BUY"
        # SELL: price crosses below MA
        elif current_price < current_ma and previous_price >= previous_ma:
            return "SELL"

        return "HOLD"

    def calculate_rsi(self, instrument: str) -> Optional[float]:
        """Calculate RSI (Relative Strength Index) for an instrument.

        Args:
            instrument: Trading instrument

        Returns:
            RSI value (0-100) or None if insufficient data
        """
        history = self.price_history[instrument]
        period = self.config.trading.rsi_period

        if len(history) < period + 1:
            return None

        # Calculate price changes
        changes = [
            history[i] - history[i - 1] for i in range(len(history) - period, len(history))
        ]

        gains = [c if c > 0 else 0 for c in changes]
        losses = [-c if c < 0 else 0 for c in changes]

        avg_gain = sum(gains) / period
        avg_loss = sum(losses) / period

        if avg_loss == 0:
            return 100.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    def is_spread_acceptable(self, bid: float, ask: float, instrument: str) -> bool:
        """Check if current spread is acceptable for trading.

        Args:
            bid: Current bid price
            ask: Current ask price
            instrument: Trading instrument

        Returns:
            True if spread is acceptable
        """
        pip_value = self.get_pip_value(instrument)
        spread_pips = (ask - bid) / pip_value
        max_spread = self.config.trading.max_spread_pips

        if spread_pips > max_spread:
            self.logger.debug(
                f"Spread too wide: {spread_pips:.1f} pips (max: {max_spread})"
            )
            return False
        return True

    def stream_and_trade(self) -> None:
        """Stream prices and execute trades based on signals."""
        instruments = self.config.trading.instruments
        params = {"instruments": ",".join(instruments)}

        pricing = PricingStream(
            accountID=self.config.oanda.account_id, params=params
        )

        self.logger.info(f"Starting trading session for: {instruments}")
        self.logger.info(
            f"Strategy: MA({self.config.trading.ma_period}) crossover | "
            f"Units: {self.config.trading.units} | "
            f"SL: {self.config.trading.stop_loss_pips} pips | "
            f"TP: {self.config.trading.take_profit_pips} pips"
        )

        try:
            for price_data in self.api.request(pricing):
                if not self._running:
                    self.logger.info("Stopping trading session")
                    break

                if price_data["type"] != "PRICE":
                    continue

                instrument = price_data["instrument"]
                bid = float(price_data["bids"][0]["price"])
                ask = float(price_data["asks"][0]["price"])
                mid_price = (bid + ask) / 2

                # Check spread
                if not self.is_spread_acceptable(bid, ask, instrument):
                    continue

                # Generate trading signal
                signal = self.calculate_ma_signal(instrument, mid_price)

                # Calculate RSI for additional context
                rsi = self.calculate_rsi(instrument)
                rsi_str = f"{rsi:.1f}" if rsi else "N/A"

                # Log price tick
                self.logger.debug(
                    f"{instrument} | Bid: {bid:.5f} | Ask: {ask:.5f} | "
                    f"Mid: {mid_price:.5f} | Signal: {signal} | RSI: {rsi_str}"
                )

                # Execute trades based on signal
                if signal in ("BUY", "SELL"):
                    # Check current positions
                    positions = self.get_open_positions()
                    has_position = any(
                        p["instrument"] == instrument
                        for p in positions.get("positions", [])
                    )

                    if not has_position:
                        units = (
                            self.config.trading.units
                            if signal == "BUY"
                            else -self.config.trading.units
                        )

                        self.place_order(
                            instrument=instrument,
                            units=units,
                            price=mid_price,
                            stop_loss_pips=self.config.trading.stop_loss_pips,
                            take_profit_pips=self.config.trading.take_profit_pips,
                        )
                    else:
                        self.logger.info(
                            f"Signal {signal} ignored - position already exists"
                        )

                # Rate limit protection
                time.sleep(self.config.trading.rate_limit_delay)

        except V20Error as e:
            self.logger.error(f"OANDA API error: {e}")
        except Exception as e:
            self.logger.exception(f"Unexpected error: {e}")


def main() -> None:
    """Main entry point for the enhanced trading bot."""
    bot = None

    def signal_handler(signum, frame):
        """Handle shutdown signals."""
        if bot:
            bot.stop()
        sys.exit(0)

    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        bot = EnhancedTradingBot()
        bot.stream_and_trade()
    except ValueError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Failed to initialize bot: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

"""Cloud-compatible OANDA Trading Bot using requests library directly."""

import os
import sys
import signal
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional
import requests
from dotenv import load_dotenv

from logger import setup_logger

# Load environment variables
load_dotenv()


@dataclass
class Trade:
    """Represents a trade execution."""
    timestamp: datetime
    instrument: str
    side: str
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
        self.trades.append(trade)

    def get_summary(self) -> Dict:
        return {
            "total_trades": len(self.trades),
            "buy_trades": sum(1 for t in self.trades if t.side == "BUY"),
            "sell_trades": sum(1 for t in self.trades if t.side == "SELL"),
        }


class CloudTradingBot:
    """Trading bot using direct OANDA REST API calls."""

    PIP_VALUES = {
        "EUR_USD": 0.0001,
        "GBP_USD": 0.0001,
        "USD_JPY": 0.01,
        "USD_CHF": 0.0001,
        "AUD_USD": 0.0001,
    }

    def __init__(self):
        self.api_key = os.getenv("OANDA_API_KEY")
        self.account_id = os.getenv("OANDA_ACCOUNT_ID")
        self.environment = os.getenv("OANDA_ENVIRONMENT", "practice")

        if not self.api_key:
            raise ValueError("OANDA_API_KEY is required")

        self.logger = setup_logger("cloud_bot", log_to_file=True)

        # Set base URL - try both endpoints
        self.base_url = None
        self.stream_url = None
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        # Auto-detect environment and account
        self._setup_connection()

        # Initialize state
        self.price_history: Dict[str, List[float]] = {inst: [] for inst in ["EUR_USD"]}
        self.trade_history = TradeHistory()
        self._running = True

        # Trading configuration
        self.instruments = ["EUR_USD"]
        self.units = 1000
        self.ma_period = 20
        self.stop_loss_pips = 20.0
        self.take_profit_pips = 40.0
        self.max_spread_pips = 3.0

    def _setup_connection(self) -> None:
        """Auto-detect environment and account ID."""
        endpoints = [
            ("practice", "https://api-fxpractice.oanda.com", "https://stream-fxpractice.oanda.com"),
            ("live", "https://api-fxtrade.oanda.com", "https://stream-fxtrade.oanda.com"),
        ]

        for env_name, api_url, stream_url in endpoints:
            self.logger.info(f"Trying {env_name} environment: {api_url}")
            try:
                response = requests.get(
                    f"{api_url}/v3/accounts",
                    headers=self.headers,
                    timeout=10
                )
                self.logger.info(f"Response: {response.status_code} - {response.text[:200]}")

                if response.status_code == 200:
                    data = response.json()
                    accounts = data.get("accounts", [])

                    if accounts:
                        self.base_url = api_url
                        self.stream_url = stream_url
                        self.environment = env_name

                        # Use first account if not specified
                        if not self.account_id:
                            self.account_id = accounts[0].get("id")

                        self.logger.info(f"Connected to {env_name} environment")
                        self.logger.info(f"Available accounts: {[a.get('id') for a in accounts]}")
                        self.logger.info(f"Using account: {self.account_id}")

                        # Verify the specified account exists
                        account_ids = [a.get("id") for a in accounts]
                        if self.account_id not in account_ids:
                            self.logger.warning(
                                f"Specified account {self.account_id} not found. "
                                f"Available: {account_ids}. Using first available."
                            )
                            self.account_id = accounts[0].get("id")

                        return
                else:
                    self.logger.info(f"{env_name} failed: {response.status_code}")

            except Exception as e:
                self.logger.info(f"{env_name} error: {e}")

        raise ValueError("Could not connect to OANDA. Check your API key.")

    def stop(self) -> None:
        """Stop the bot gracefully."""
        self._running = False
        self.logger.info("Shutdown signal received")
        summary = self.trade_history.get_summary()
        self.logger.info(f"Session summary: {summary}")

    def get_account_info(self) -> Optional[Dict]:
        """Get account information."""
        url = f"{self.base_url}/v3/accounts/{self.account_id}"
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            if response.status_code == 200:
                return response.json().get("account", {})
            else:
                self.logger.error(f"Account info error: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            self.logger.exception(f"Error getting account info: {e}")
            return None

    def get_prices(self, instruments: List[str]) -> Optional[Dict]:
        """Get current prices for instruments."""
        url = f"{self.base_url}/v3/accounts/{self.account_id}/pricing"
        params = {"instruments": ",".join(instruments)}
        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                self.logger.error(f"Pricing error: {response.status_code}")
                return None
        except Exception as e:
            self.logger.exception(f"Error getting prices: {e}")
            return None

    def get_open_positions(self) -> List[Dict]:
        """Get open positions."""
        url = f"{self.base_url}/v3/accounts/{self.account_id}/openPositions"
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            if response.status_code == 200:
                return response.json().get("positions", [])
            return []
        except Exception as e:
            self.logger.exception(f"Error getting positions: {e}")
            return []

    def place_order(self, instrument: str, units: int, price: float,
                   stop_loss_pips: Optional[float] = None,
                   take_profit_pips: Optional[float] = None) -> Optional[str]:
        """Place a market order."""
        pip_value = self.PIP_VALUES.get(instrument, 0.0001)
        is_buy = units > 0

        order_data = {
            "order": {
                "type": "MARKET",
                "instrument": instrument,
                "units": str(units),
                "timeInForce": "FOK",
                "positionFill": "DEFAULT"
            }
        }

        # Add stop loss
        if stop_loss_pips:
            sl_distance = stop_loss_pips * pip_value
            sl_price = price - sl_distance if is_buy else price + sl_distance
            order_data["order"]["stopLossOnFill"] = {
                "price": f"{sl_price:.5f}",
                "timeInForce": "GTC"
            }

        # Add take profit
        if take_profit_pips:
            tp_distance = take_profit_pips * pip_value
            tp_price = price + tp_distance if is_buy else price - tp_distance
            order_data["order"]["takeProfitOnFill"] = {
                "price": f"{tp_price:.5f}",
                "timeInForce": "GTC"
            }

        url = f"{self.base_url}/v3/accounts/{self.account_id}/orders"
        try:
            response = requests.post(url, headers=self.headers, json=order_data, timeout=10)
            if response.status_code == 201:
                result = response.json()
                order_id = result.get("orderFillTransaction", {}).get("id")
                side = "BUY" if is_buy else "SELL"

                self.logger.info(f"ORDER EXECUTED | {side} {abs(units)} {instrument} @ {price:.5f}")

                trade = Trade(
                    timestamp=datetime.now(),
                    instrument=instrument,
                    side=side,
                    units=abs(units),
                    price=price,
                    stop_loss=sl_price if stop_loss_pips else None,
                    take_profit=tp_price if take_profit_pips else None,
                    order_id=order_id
                )
                self.trade_history.add_trade(trade)
                return order_id
            else:
                self.logger.error(f"Order failed: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            self.logger.exception(f"Error placing order: {e}")
            return None

    def calculate_ma_signal(self, instrument: str, price: float) -> str:
        """Calculate MA crossover signal."""
        history = self.price_history[instrument]
        history.append(price)

        if len(history) > self.ma_period + 1:
            history.pop(0)

        if len(history) < self.ma_period + 1:
            return "HOLD"

        current_ma = sum(history[-self.ma_period:]) / self.ma_period
        previous_ma = sum(history[-self.ma_period - 1:-1]) / self.ma_period
        current_price = history[-1]
        previous_price = history[-2]

        if current_price > current_ma and previous_price <= previous_ma:
            return "BUY"
        elif current_price < current_ma and previous_price >= previous_ma:
            return "SELL"

        return "HOLD"

    def is_spread_acceptable(self, bid: float, ask: float, instrument: str) -> bool:
        """Check if spread is acceptable."""
        pip_value = self.PIP_VALUES.get(instrument, 0.0001)
        spread_pips = (ask - bid) / pip_value
        return spread_pips <= self.max_spread_pips

    def run(self) -> None:
        """Main trading loop using polling."""
        self.logger.info(f"Starting trading bot for: {self.instruments}")
        self.logger.info(f"Strategy: MA({self.ma_period}) | Units: {self.units} | "
                        f"SL: {self.stop_loss_pips} pips | TP: {self.take_profit_pips} pips")

        # Verify account connection
        account = self.get_account_info()
        if account:
            self.logger.info(f"Account balance: {account.get('balance', 'N/A')} {account.get('currency', '')}")
        else:
            self.logger.error("Failed to connect to account")
            return

        poll_interval = 1  # seconds

        while self._running:
            try:
                prices = self.get_prices(self.instruments)
                if not prices:
                    time.sleep(poll_interval)
                    continue

                for price_data in prices.get("prices", []):
                    instrument = price_data.get("instrument")
                    bids = price_data.get("bids", [])
                    asks = price_data.get("asks", [])

                    if not bids or not asks:
                        continue

                    bid = float(bids[0]["price"])
                    ask = float(asks[0]["price"])
                    mid_price = (bid + ask) / 2

                    if not self.is_spread_acceptable(bid, ask, instrument):
                        continue

                    signal = self.calculate_ma_signal(instrument, mid_price)

                    if signal in ("BUY", "SELL"):
                        positions = self.get_open_positions()
                        has_position = any(p["instrument"] == instrument for p in positions)

                        if not has_position:
                            units = self.units if signal == "BUY" else -self.units
                            self.place_order(
                                instrument=instrument,
                                units=units,
                                price=mid_price,
                                stop_loss_pips=self.stop_loss_pips,
                                take_profit_pips=self.take_profit_pips
                            )
                        else:
                            self.logger.debug(f"Signal {signal} ignored - position exists")

                time.sleep(poll_interval)

            except KeyboardInterrupt:
                break
            except Exception as e:
                self.logger.exception(f"Error in main loop: {e}")
                time.sleep(5)

        self.logger.info("Trading bot stopped")


def main():
    bot = None

    def signal_handler(signum, frame):
        if bot:
            bot.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        bot = CloudTradingBot()
        bot.run()
    except ValueError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Failed to start bot: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

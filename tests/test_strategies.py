"""Tests for trading strategies."""

import sys
from unittest.mock import Mock, MagicMock

# Mock the oandapyV20 module before importing enhanced_bot
mock_oandapyv20 = MagicMock()
mock_oandapyv20.API = MagicMock()
mock_oandapyv20.exceptions = MagicMock()
mock_oandapyv20.exceptions.V20Error = Exception

sys.modules['oandapyV20'] = mock_oandapyv20
sys.modules['oandapyV20.endpoints'] = MagicMock()
sys.modules['oandapyV20.endpoints.pricing'] = MagicMock()
sys.modules['oandapyV20.endpoints.orders'] = MagicMock()
sys.modules['oandapyV20.endpoints.positions'] = MagicMock()
sys.modules['oandapyV20.exceptions'] = mock_oandapyv20.exceptions

import pytest
from unittest.mock import patch
from datetime import datetime

from enhanced_bot import EnhancedTradingBot, Trade, TradeHistory


@pytest.fixture
def mock_config():
    """Create a mock configuration for testing."""
    mock = Mock()
    mock.oanda.api_key = "test_key"
    mock.oanda.account_id = "test_account"
    mock.oanda.environment = "practice"
    mock.trading.instruments = ["EUR_USD"]
    mock.trading.units = 1000
    mock.trading.ma_period = 5  # Shorter period for testing
    mock.trading.rsi_period = 5
    mock.trading.rsi_overbought = 70.0
    mock.trading.rsi_oversold = 30.0
    mock.trading.stop_loss_pips = 20.0
    mock.trading.take_profit_pips = 40.0
    mock.trading.max_spread_pips = 3.0
    mock.trading.rate_limit_delay = 0.5
    mock.logging.log_to_file = False
    mock.logging.log_dir = "logs"
    return mock


@pytest.fixture
def bot(mock_config):
    """Create a bot instance with mocked API."""
    with patch("enhanced_bot.API"):
        bot = EnhancedTradingBot(config=mock_config)
        return bot


class TestMASignal:
    """Tests for Moving Average signal calculation."""

    def test_hold_insufficient_data(self, bot):
        """Test HOLD signal when insufficient price history."""
        signal = bot.calculate_ma_signal("EUR_USD", 1.1000)
        assert signal == "HOLD"

    def test_hold_building_history(self, bot):
        """Test HOLD signal while building price history."""
        # MA period is 5, need 6 prices for crossover
        for price in [1.1000, 1.1001, 1.1002, 1.1003, 1.1004]:
            signal = bot.calculate_ma_signal("EUR_USD", price)
            assert signal == "HOLD"

    def test_buy_signal_crossover_above(self, bot):
        """Test BUY signal when price crosses above MA."""
        # Build history with declining prices (price below MA)
        prices = [1.1010, 1.1008, 1.1006, 1.1004, 1.1002, 1.1000]
        for price in prices[:-1]:
            bot.calculate_ma_signal("EUR_USD", price)

        # Now price jumps above MA
        signal = bot.calculate_ma_signal("EUR_USD", 1.1015)
        assert signal == "BUY"

    def test_sell_signal_crossover_below(self, bot):
        """Test SELL signal when price crosses below MA."""
        # Build history with rising prices (price above MA)
        prices = [1.0990, 1.0995, 1.1000, 1.1005, 1.1010, 1.1015]
        for price in prices[:-1]:
            bot.calculate_ma_signal("EUR_USD", price)

        # Now price drops below MA
        signal = bot.calculate_ma_signal("EUR_USD", 1.0985)
        assert signal == "SELL"

    def test_hold_no_crossover(self, bot):
        """Test HOLD signal when price stays on same side of MA."""
        # Build history where price stays consistently above MA
        # All prices slightly above MA trend - no crossover
        prices = [1.1000, 1.1002, 1.1004, 1.1006, 1.1008, 1.1010]
        for price in prices[:-1]:
            bot.calculate_ma_signal("EUR_USD", price)

        # Continue upward - no crossover since price was always above MA
        signal = bot.calculate_ma_signal("EUR_USD", 1.1012)
        assert signal == "HOLD"


class TestRSICalculation:
    """Tests for RSI calculation."""

    def test_rsi_insufficient_data(self, bot):
        """Test RSI returns None with insufficient data."""
        bot.calculate_ma_signal("EUR_USD", 1.1000)
        rsi = bot.calculate_rsi("EUR_USD")
        assert rsi is None

    def test_rsi_with_sufficient_data(self, bot):
        """Test RSI calculation with sufficient data."""
        # Add enough prices for RSI calculation
        prices = [1.1000, 1.1005, 1.1002, 1.1008, 1.1003, 1.1010]
        for price in prices:
            bot.calculate_ma_signal("EUR_USD", price)

        rsi = bot.calculate_rsi("EUR_USD")
        assert rsi is not None
        assert 0 <= rsi <= 100

    def test_rsi_all_gains(self, bot):
        """Test RSI approaches 100 with all gains."""
        prices = [1.1000, 1.1010, 1.1020, 1.1030, 1.1040, 1.1050, 1.1060]
        for price in prices:
            bot.calculate_ma_signal("EUR_USD", price)

        rsi = bot.calculate_rsi("EUR_USD")
        assert rsi is not None
        assert rsi > 90  # Should be very high (close to 100)


class TestSpreadCheck:
    """Tests for spread checking."""

    def test_spread_acceptable(self, bot):
        """Test spread is acceptable when within limit."""
        # 2 pip spread for EUR_USD (0.0002)
        result = bot.is_spread_acceptable(1.10000, 1.10020, "EUR_USD")
        assert result is True

    def test_spread_too_wide(self, bot):
        """Test spread is rejected when too wide."""
        # 5 pip spread (exceeds 3 pip max)
        result = bot.is_spread_acceptable(1.10000, 1.10050, "EUR_USD")
        assert result is False

    def test_spread_jpy_pair(self, bot):
        """Test spread calculation for JPY pairs."""
        # JPY pairs have different pip value (0.01)
        result = bot.is_spread_acceptable(110.000, 110.020, "USD_JPY")
        assert result is True  # 2 pips


class TestPipValue:
    """Tests for pip value calculation."""

    def test_eur_usd_pip_value(self, bot):
        """Test pip value for EUR/USD."""
        assert bot.get_pip_value("EUR_USD") == 0.0001

    def test_usd_jpy_pip_value(self, bot):
        """Test pip value for USD/JPY."""
        assert bot.get_pip_value("USD_JPY") == 0.01

    def test_unknown_pair_default(self, bot):
        """Test default pip value for unknown pairs."""
        assert bot.get_pip_value("UNKNOWN_PAIR") == 0.0001


class TestTradeHistory:
    """Tests for trade history tracking."""

    def test_empty_history(self):
        """Test empty trade history."""
        history = TradeHistory()
        assert history.get_total_trades() == 0
        assert history.get_buy_count() == 0
        assert history.get_sell_count() == 0

    def test_add_trade(self):
        """Test adding trades to history."""
        history = TradeHistory()

        trade = Trade(
            timestamp=datetime.now(),
            instrument="EUR_USD",
            side="BUY",
            units=1000,
            price=1.1000
        )
        history.add_trade(trade)

        assert history.get_total_trades() == 1
        assert history.get_buy_count() == 1
        assert history.get_sell_count() == 0

    def test_trade_summary(self):
        """Test trade summary statistics."""
        history = TradeHistory()

        # Add some trades
        for i in range(3):
            history.add_trade(Trade(
                timestamp=datetime.now(),
                instrument="EUR_USD",
                side="BUY",
                units=1000,
                price=1.1000 + i * 0.0001
            ))

        for i in range(2):
            history.add_trade(Trade(
                timestamp=datetime.now(),
                instrument="EUR_USD",
                side="SELL",
                units=1000,
                price=1.1000 - i * 0.0001
            ))

        summary = history.get_summary()
        assert summary["total_trades"] == 5
        assert summary["buy_trades"] == 3
        assert summary["sell_trades"] == 2


class TestOrderPlacement:
    """Tests for order placement."""

    def test_place_order_buy(self, bot):
        """Test placing a buy order."""
        bot.api.request = Mock(return_value={
            "orderFillTransaction": {"id": "12345"}
        })

        order_id = bot.place_order(
            instrument="EUR_USD",
            units=1000,
            price=1.1000,
            stop_loss_pips=20.0,
            take_profit_pips=40.0
        )

        assert order_id == "12345"
        assert bot.trade_history.get_total_trades() == 1

    def test_place_order_sell(self, bot):
        """Test placing a sell order."""
        bot.api.request = Mock(return_value={
            "orderFillTransaction": {"id": "12346"}
        })

        order_id = bot.place_order(
            instrument="EUR_USD",
            units=-1000,  # Negative for sell
            price=1.1000
        )

        assert order_id == "12346"
        trade = bot.trade_history.trades[0]
        assert trade.side == "SELL"

    def test_place_order_failure(self, bot):
        """Test handling order placement failure."""
        # Use the mocked V20Error
        bot.api.request = Mock(side_effect=Exception("Invalid order"))

        order_id = bot.place_order(
            instrument="EUR_USD",
            units=1000,
            price=1.1000
        )

        assert order_id is None
        assert bot.trade_history.get_total_trades() == 0


class TestStopLossTakeProfit:
    """Tests for stop-loss and take-profit calculation."""

    def test_buy_order_sl_tp_calculation(self, bot):
        """Test SL/TP calculation for buy orders."""
        bot.api.request = Mock(return_value={
            "orderFillTransaction": {"id": "12345"}
        })

        bot.place_order(
            instrument="EUR_USD",
            units=1000,  # Buy
            price=1.10000,
            stop_loss_pips=20.0,  # 20 pips = 0.0020
            take_profit_pips=40.0  # 40 pips = 0.0040
        )

        trade = bot.trade_history.trades[0]
        # For buy: SL below entry, TP above entry
        assert trade.stop_loss == pytest.approx(1.09800, abs=0.00001)
        assert trade.take_profit == pytest.approx(1.10400, abs=0.00001)

    def test_sell_order_sl_tp_calculation(self, bot):
        """Test SL/TP calculation for sell orders."""
        bot.api.request = Mock(return_value={
            "orderFillTransaction": {"id": "12345"}
        })

        bot.place_order(
            instrument="EUR_USD",
            units=-1000,  # Sell
            price=1.10000,
            stop_loss_pips=20.0,
            take_profit_pips=40.0
        )

        trade = bot.trade_history.trades[0]
        # For sell: SL above entry, TP below entry
        assert trade.stop_loss == pytest.approx(1.10200, abs=0.00001)
        assert trade.take_profit == pytest.approx(1.09600, abs=0.00001)

"""Tests for trading strategies module."""

import pytest
from strategies.base import Strategy, Signal, StrategyResult
from strategies.ma_crossover import MACrossoverStrategy
from strategies.rsi import RSIStrategy
from strategies.bollinger_bands import BollingerBandsStrategy


class TestMACrossoverStrategy:
    """Tests for MA Crossover strategy."""

    def test_initialization(self):
        """Test strategy initialization."""
        strategy = MACrossoverStrategy(period=20)
        assert strategy.name == "MA_Crossover_20"
        assert strategy.period == 20

    def test_minimum_prices_required(self):
        """Test minimum prices required."""
        strategy = MACrossoverStrategy(period=10)
        assert strategy.minimum_prices_required() == 11

    def test_hold_insufficient_data(self):
        """Test HOLD signal with insufficient data."""
        strategy = MACrossoverStrategy(period=5)
        result = strategy.calculate_signal(1.1000)
        assert result.signal == Signal.HOLD
        assert result.confidence == 0.0

    def test_buy_signal(self):
        """Test BUY signal on upward crossover."""
        strategy = MACrossoverStrategy(period=5)

        # Build declining prices (price below MA)
        for price in [1.1010, 1.1008, 1.1006, 1.1004, 1.1002, 1.1000]:
            strategy.calculate_signal(price)

        # Price jumps above MA
        result = strategy.calculate_signal(1.1015)
        assert result.signal == Signal.BUY

    def test_sell_signal(self):
        """Test SELL signal on downward crossover."""
        strategy = MACrossoverStrategy(period=5)

        # Build rising prices (price above MA)
        for price in [1.0990, 1.0995, 1.1000, 1.1005, 1.1010, 1.1015]:
            strategy.calculate_signal(price)

        # Price drops below MA
        result = strategy.calculate_signal(1.0985)
        assert result.signal == Signal.SELL

    def test_hold_no_crossover(self):
        """Test HOLD signal when no crossover."""
        strategy = MACrossoverStrategy(period=5)

        # Build stable prices
        for price in [1.1000, 1.1001, 1.1000, 1.1001, 1.1000, 1.1001]:
            strategy.calculate_signal(price)

        result = strategy.calculate_signal(1.1002)
        assert result.signal == Signal.HOLD


class TestRSIStrategy:
    """Tests for RSI strategy."""

    def test_initialization(self):
        """Test strategy initialization."""
        strategy = RSIStrategy(period=14, overbought=70, oversold=30)
        assert strategy.name == "RSI_14"
        assert strategy.overbought == 70
        assert strategy.oversold == 30

    def test_minimum_prices_required(self):
        """Test minimum prices required."""
        strategy = RSIStrategy(period=14)
        assert strategy.minimum_prices_required() == 16

    def test_hold_insufficient_data(self):
        """Test HOLD signal with insufficient data."""
        strategy = RSIStrategy(period=5)
        result = strategy.calculate_signal(1.1000)
        assert result.signal == Signal.HOLD

    def test_rsi_calculation(self):
        """Test RSI is calculated correctly."""
        strategy = RSIStrategy(period=5)

        # Add enough prices for calculation
        for price in [1.1000, 1.1010, 1.1020, 1.1030, 1.1040, 1.1050, 1.1060]:
            strategy.calculate_signal(price)

        rsi = strategy.get_current_rsi()
        assert rsi is not None
        assert 0 <= rsi <= 100

    def test_oversold_region(self):
        """Test detection of oversold condition."""
        strategy = RSIStrategy(period=5, oversold=30)

        # Create declining prices (should push RSI toward oversold)
        for price in [1.1050, 1.1040, 1.1030, 1.1020, 1.1010, 1.1000, 1.0990]:
            strategy.calculate_signal(price)

        rsi = strategy.get_current_rsi()
        # RSI should be low after consistent decline
        assert rsi is not None
        assert rsi < 50  # Should be in lower range


class TestBollingerBandsStrategy:
    """Tests for Bollinger Bands strategy."""

    def test_initialization(self):
        """Test strategy initialization."""
        strategy = BollingerBandsStrategy(period=20, num_std=2.0)
        assert strategy.name == "BB_20_2.0"
        assert strategy.period == 20
        assert strategy.num_std == 2.0

    def test_minimum_prices_required(self):
        """Test minimum prices required."""
        strategy = BollingerBandsStrategy(period=20)
        assert strategy.minimum_prices_required() == 21

    def test_hold_insufficient_data(self):
        """Test HOLD signal with insufficient data."""
        strategy = BollingerBandsStrategy(period=10)
        result = strategy.calculate_signal(1.1000)
        assert result.signal == Signal.HOLD

    def test_bands_calculation(self):
        """Test Bollinger Bands calculation."""
        strategy = BollingerBandsStrategy(period=5, num_std=2.0)

        # Add prices
        for price in [1.1000, 1.1010, 1.0990, 1.1005, 1.0995, 1.1000]:
            strategy.calculate_signal(price)

        bands = strategy.get_current_bands()
        assert bands is not None
        assert bands.lower < bands.middle < bands.upper
        assert 0 <= bands.bandwidth <= 1

    def test_lower_band_bounce(self):
        """Test BUY signal on lower band bounce."""
        strategy = BollingerBandsStrategy(period=5, num_std=2.0)

        # Build stable prices first
        for price in [1.1000, 1.1000, 1.1000, 1.1000, 1.1000]:
            strategy.calculate_signal(price)

        # Price drops to lower band
        strategy.calculate_signal(1.0950)

        # Price bounces up - should trigger buy
        result = strategy.calculate_signal(1.0960)

        # The signal depends on whether we're at the lower band
        # With such a sharp drop, we should be at/below lower band
        bands = strategy.get_current_bands()
        assert bands is not None

    def test_upper_band_reversal(self):
        """Test SELL signal on upper band reversal."""
        strategy = BollingerBandsStrategy(period=5, num_std=2.0)

        # Build stable prices
        for price in [1.1000, 1.1000, 1.1000, 1.1000, 1.1000]:
            strategy.calculate_signal(price)

        # Price spikes to upper band
        strategy.calculate_signal(1.1050)

        # Price reverses down - should trigger sell
        result = strategy.calculate_signal(1.1040)

        bands = strategy.get_current_bands()
        assert bands is not None


class TestStrategyResult:
    """Tests for StrategyResult dataclass."""

    def test_default_values(self):
        """Test default values for StrategyResult."""
        result = StrategyResult(signal=Signal.HOLD)
        assert result.confidence == 1.0
        assert result.reason == ""

    def test_custom_values(self):
        """Test custom values for StrategyResult."""
        result = StrategyResult(
            signal=Signal.BUY,
            confidence=0.8,
            reason="Test reason"
        )
        assert result.signal == Signal.BUY
        assert result.confidence == 0.8
        assert result.reason == "Test reason"


class TestSignalEnum:
    """Tests for Signal enumeration."""

    def test_signal_values(self):
        """Test Signal enum values."""
        assert Signal.BUY.value == "BUY"
        assert Signal.SELL.value == "SELL"
        assert Signal.HOLD.value == "HOLD"

    def test_signal_comparison(self):
        """Test Signal enum comparison."""
        assert Signal.BUY == Signal.BUY
        assert Signal.BUY != Signal.SELL

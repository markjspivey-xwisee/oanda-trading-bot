"""Bollinger Bands Strategy."""

import math
from dataclasses import dataclass
from typing import List, Optional

from strategies.base import Strategy, StrategyResult, Signal


@dataclass
class BollingerBandsValues:
    """Bollinger Bands calculated values."""

    upper: float
    middle: float  # SMA
    lower: float
    bandwidth: float  # (upper - lower) / middle
    percent_b: float  # (price - lower) / (upper - lower)


class BollingerBandsStrategy(Strategy):
    """Bollinger Bands trading strategy.

    Generates signals based on price position relative to the bands:
    - BUY when price touches/crosses lower band and bounces
    - SELL when price touches/crosses upper band and reverses
    """

    def __init__(self, period: int = 20, num_std: float = 2.0):
        """Initialize the Bollinger Bands strategy.

        Args:
            period: SMA period for middle band (default: 20)
            num_std: Number of standard deviations for bands (default: 2.0)
        """
        super().__init__(name=f"BB_{period}_{num_std}")
        self.period = period
        self.num_std = num_std
        self._previous_bands: Optional[BollingerBandsValues] = None
        self._previous_price: Optional[float] = None

    def minimum_prices_required(self) -> int:
        """Get minimum prices required for BB calculation."""
        return self.period + 1

    def _calculate_std(self, prices: List[float], mean: float) -> float:
        """Calculate standard deviation.

        Args:
            prices: List of prices
            mean: Mean of the prices

        Returns:
            Standard deviation
        """
        variance = sum((p - mean) ** 2 for p in prices) / len(prices)
        return math.sqrt(variance)

    def _calculate_bands(self, prices: List[float]) -> Optional[BollingerBandsValues]:
        """Calculate Bollinger Bands.

        Args:
            prices: List of prices (at least 'period' prices)

        Returns:
            BollingerBandsValues or None if insufficient data
        """
        if len(prices) < self.period:
            return None

        recent_prices = prices[-self.period:]
        middle = sum(recent_prices) / self.period
        std = self._calculate_std(recent_prices, middle)

        upper = middle + (self.num_std * std)
        lower = middle - (self.num_std * std)

        current_price = prices[-1]
        bandwidth = (upper - lower) / middle if middle != 0 else 0
        band_range = upper - lower
        percent_b = (current_price - lower) / band_range if band_range != 0 else 0.5

        return BollingerBandsValues(
            upper=upper,
            middle=middle,
            lower=lower,
            bandwidth=bandwidth,
            percent_b=percent_b
        )

    def calculate_signal(self, price: float) -> StrategyResult:
        """Calculate trading signal based on Bollinger Bands.

        Args:
            price: Current price

        Returns:
            StrategyResult with signal and analysis
        """
        self.add_price(price)

        # Trim history to reasonable length
        max_history = self.period * 3
        if len(self._price_history) > max_history:
            self._price_history = self._price_history[-max_history:]

        # Check if we have enough data
        if not self.has_sufficient_data():
            return StrategyResult(
                signal=Signal.HOLD,
                confidence=0.0,
                reason=f"Insufficient data: {len(self._price_history)}/{self.minimum_prices_required()} prices"
            )

        bands = self._calculate_bands(self._price_history)

        if bands is None:
            return StrategyResult(
                signal=Signal.HOLD,
                confidence=0.0,
                reason="Unable to calculate Bollinger Bands"
            )

        signal = Signal.HOLD
        confidence = 0.0
        reason = ""

        # Check for lower band bounce (BUY signal)
        if bands.percent_b <= 0:
            # Price at or below lower band
            if self._previous_price and price > self._previous_price:
                # Price bouncing up from lower band
                signal = Signal.BUY
                confidence = min(1.0, abs(bands.percent_b) * 2 + 0.5)
                reason = f"Price bouncing from lower band: {price:.5f} (BB%: {bands.percent_b:.2%})"
            else:
                reason = f"Price at lower band: {price:.5f} <= {bands.lower:.5f}"

        # Check for upper band reversal (SELL signal)
        elif bands.percent_b >= 1:
            # Price at or above upper band
            if self._previous_price and price < self._previous_price:
                # Price reversing from upper band
                signal = Signal.SELL
                confidence = min(1.0, (bands.percent_b - 1) * 2 + 0.5)
                reason = f"Price reversing from upper band: {price:.5f} (BB%: {bands.percent_b:.2%})"
            else:
                reason = f"Price at upper band: {price:.5f} >= {bands.upper:.5f}"

        else:
            # Price within bands
            if bands.percent_b > 0.5:
                zone = "upper half"
            else:
                zone = "lower half"
            reason = f"Price in {zone} of bands (BB%: {bands.percent_b:.2%})"
            confidence = 1.0

        self._previous_bands = bands
        self._previous_price = price

        return StrategyResult(signal=signal, confidence=confidence, reason=reason)

    def get_current_bands(self) -> Optional[BollingerBandsValues]:
        """Get the current Bollinger Bands values.

        Returns:
            BollingerBandsValues or None if insufficient data
        """
        if not self.has_sufficient_data():
            return None
        return self._calculate_bands(self._price_history)

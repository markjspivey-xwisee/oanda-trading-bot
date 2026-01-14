"""Moving Average Crossover Strategy."""

from typing import Optional

from strategies.base import Strategy, StrategyResult, Signal


class MACrossoverStrategy(Strategy):
    """Moving Average Crossover trading strategy.

    Generates BUY signals when price crosses above the moving average
    and SELL signals when price crosses below the moving average.
    """

    def __init__(self, period: int = 20):
        """Initialize the MA Crossover strategy.

        Args:
            period: Moving average period (default: 20)
        """
        super().__init__(name=f"MA_Crossover_{period}")
        self.period = period
        self._previous_ma: Optional[float] = None

    def minimum_prices_required(self) -> int:
        """Get minimum prices required for crossover detection."""
        return self.period + 1

    def _calculate_ma(self, prices: list) -> float:
        """Calculate moving average for given prices.

        Args:
            prices: List of prices

        Returns:
            Moving average value
        """
        return sum(prices) / len(prices)

    def calculate_signal(self, price: float) -> StrategyResult:
        """Calculate trading signal based on MA crossover.

        Args:
            price: Current price

        Returns:
            StrategyResult with signal and analysis
        """
        self.add_price(price)

        # Trim history to necessary length
        if len(self._price_history) > self.period + 1:
            self._price_history.pop(0)

        # Check if we have enough data
        if not self.has_sufficient_data():
            return StrategyResult(
                signal=Signal.HOLD,
                confidence=0.0,
                reason=f"Insufficient data: {len(self._price_history)}/{self.minimum_prices_required()} prices"
            )

        # Calculate current and previous MA
        current_ma = self._calculate_ma(self._price_history[-self.period:])
        previous_ma = self._calculate_ma(self._price_history[-self.period - 1:-1])

        current_price = self._price_history[-1]
        previous_price = self._price_history[-2]

        # Calculate distance from MA for confidence
        distance_pct = abs(current_price - current_ma) / current_ma * 100

        # Generate signal based on crossover
        if current_price > current_ma and previous_price <= previous_ma:
            confidence = min(1.0, distance_pct / 0.5)  # Higher distance = higher confidence
            return StrategyResult(
                signal=Signal.BUY,
                confidence=confidence,
                reason=f"Price crossed above MA({self.period}): {current_price:.5f} > {current_ma:.5f}"
            )
        elif current_price < current_ma and previous_price >= previous_ma:
            confidence = min(1.0, distance_pct / 0.5)
            return StrategyResult(
                signal=Signal.SELL,
                confidence=confidence,
                reason=f"Price crossed below MA({self.period}): {current_price:.5f} < {current_ma:.5f}"
            )

        # No crossover - determine trend
        trend = "bullish" if current_price > current_ma else "bearish"
        return StrategyResult(
            signal=Signal.HOLD,
            confidence=1.0,
            reason=f"No crossover. Price {trend} relative to MA({self.period})"
        )

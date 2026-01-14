"""RSI (Relative Strength Index) Strategy."""

from typing import List, Optional

from strategies.base import Strategy, StrategyResult, Signal


class RSIStrategy(Strategy):
    """RSI-based trading strategy.

    Generates BUY signals when RSI crosses from oversold territory
    and SELL signals when RSI crosses from overbought territory.
    """

    def __init__(
        self,
        period: int = 14,
        overbought: float = 70.0,
        oversold: float = 30.0
    ):
        """Initialize the RSI strategy.

        Args:
            period: RSI calculation period (default: 14)
            overbought: Overbought threshold (default: 70)
            oversold: Oversold threshold (default: 30)
        """
        super().__init__(name=f"RSI_{period}")
        self.period = period
        self.overbought = overbought
        self.oversold = oversold
        self._previous_rsi: Optional[float] = None

    def minimum_prices_required(self) -> int:
        """Get minimum prices required for RSI calculation."""
        return self.period + 2  # Need extra for price changes

    def _calculate_rsi(self, prices: List[float]) -> Optional[float]:
        """Calculate RSI for the given prices.

        Args:
            prices: List of prices (at least period + 1)

        Returns:
            RSI value (0-100) or None if insufficient data
        """
        if len(prices) < self.period + 1:
            return None

        # Calculate price changes
        changes = [prices[i] - prices[i - 1] for i in range(1, len(prices))]

        # Use only the last 'period' changes
        recent_changes = changes[-self.period:]

        gains = [c if c > 0 else 0 for c in recent_changes]
        losses = [-c if c < 0 else 0 for c in recent_changes]

        avg_gain = sum(gains) / self.period
        avg_loss = sum(losses) / self.period

        if avg_loss == 0:
            return 100.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    def calculate_signal(self, price: float) -> StrategyResult:
        """Calculate trading signal based on RSI.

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

        current_rsi = self._calculate_rsi(self._price_history)

        if current_rsi is None:
            return StrategyResult(
                signal=Signal.HOLD,
                confidence=0.0,
                reason="Unable to calculate RSI"
            )

        # Calculate signal based on RSI levels and crossovers
        signal = Signal.HOLD
        confidence = 0.0
        reason = ""

        # Check for oversold bounce (BUY signal)
        if current_rsi < self.oversold:
            # Currently oversold - potential buy when it starts rising
            reason = f"RSI in oversold territory: {current_rsi:.1f} < {self.oversold}"
            if self._previous_rsi and current_rsi > self._previous_rsi:
                signal = Signal.BUY
                confidence = min(1.0, (self.oversold - current_rsi) / 20 + 0.5)
                reason = f"RSI bouncing from oversold: {self._previous_rsi:.1f} -> {current_rsi:.1f}"

        # Check for overbought reversal (SELL signal)
        elif current_rsi > self.overbought:
            # Currently overbought - potential sell when it starts falling
            reason = f"RSI in overbought territory: {current_rsi:.1f} > {self.overbought}"
            if self._previous_rsi and current_rsi < self._previous_rsi:
                signal = Signal.SELL
                confidence = min(1.0, (current_rsi - self.overbought) / 20 + 0.5)
                reason = f"RSI falling from overbought: {self._previous_rsi:.1f} -> {current_rsi:.1f}"

        else:
            # RSI in neutral zone
            reason = f"RSI in neutral zone: {current_rsi:.1f}"
            confidence = 1.0

        self._previous_rsi = current_rsi

        return StrategyResult(signal=signal, confidence=confidence, reason=reason)

    def get_current_rsi(self) -> Optional[float]:
        """Get the current RSI value.

        Returns:
            Current RSI value or None if insufficient data
        """
        if not self.has_sufficient_data():
            return None
        return self._calculate_rsi(self._price_history)

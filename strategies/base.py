"""Base strategy interface for trading strategies."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional


class Signal(Enum):
    """Trading signal enumeration."""

    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass
class StrategyResult:
    """Result of strategy signal calculation."""

    signal: Signal
    confidence: float = 1.0  # Confidence level (0-1)
    reason: str = ""  # Explanation of the signal


class Strategy(ABC):
    """Abstract base class for trading strategies."""

    def __init__(self, name: str):
        """Initialize the strategy.

        Args:
            name: Strategy name for identification
        """
        self.name = name
        self._price_history: List[float] = []

    @property
    def price_history(self) -> List[float]:
        """Get the current price history."""
        return self._price_history

    def add_price(self, price: float) -> None:
        """Add a price to the history.

        Args:
            price: The price to add
        """
        self._price_history.append(price)

    def clear_history(self) -> None:
        """Clear the price history."""
        self._price_history.clear()

    @abstractmethod
    def calculate_signal(self, price: float) -> StrategyResult:
        """Calculate the trading signal for the current price.

        Args:
            price: Current price

        Returns:
            StrategyResult with signal, confidence, and reason
        """
        pass

    @abstractmethod
    def minimum_prices_required(self) -> int:
        """Get the minimum number of prices required for signal calculation.

        Returns:
            Minimum number of prices needed
        """
        pass

    def has_sufficient_data(self) -> bool:
        """Check if there's sufficient data for signal calculation.

        Returns:
            True if sufficient data is available
        """
        return len(self._price_history) >= self.minimum_prices_required()

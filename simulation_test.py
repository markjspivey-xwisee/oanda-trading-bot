"""Simulation test to demonstrate bot functionality without OANDA API."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, field

# Import our modules that don't depend on oandapyV20
from strategies.base import Signal, StrategyResult
from strategies.ma_crossover import MACrossoverStrategy
from strategies.rsi import RSIStrategy
from strategies.bollinger_bands import BollingerBandsStrategy
from logger import setup_logger


@dataclass
class SimulatedTrade:
    """Simulated trade for testing."""
    timestamp: datetime
    instrument: str
    side: str
    units: int
    entry_price: float
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None


@dataclass
class SimulationResult:
    """Results from simulation."""
    trades: List[SimulatedTrade] = field(default_factory=list)
    total_signals: int = 0
    buy_signals: int = 0
    sell_signals: int = 0
    hold_signals: int = 0


def generate_price_data(base_price: float = 1.1000, num_ticks: int = 100) -> List[float]:
    """Generate simulated price data with trends and reversals."""
    import random
    random.seed(42)  # For reproducibility

    prices = []
    price = base_price
    trend = 1  # 1 for up, -1 for down
    trend_duration = 0

    for i in range(num_ticks):
        # Change trend occasionally
        trend_duration += 1
        if trend_duration > random.randint(15, 30):
            trend = -trend
            trend_duration = 0

        # Add some noise with trend bias
        change = random.gauss(0.00005 * trend, 0.0002)
        price = max(0.9, min(1.3, price + change))  # Keep price in reasonable range
        prices.append(round(price, 5))

    return prices


def run_simulation():
    """Run a simulation of the trading bot with sample data."""
    logger = setup_logger("simulation", log_to_file=False)

    logger.info("=" * 60)
    logger.info("OANDA TRADING BOT - SIMULATION TEST")
    logger.info("=" * 60)

    # Generate simulated price data
    prices = generate_price_data(base_price=1.10000, num_ticks=100)

    # Initialize strategies
    strategies = {
        "MA Crossover (20)": MACrossoverStrategy(period=20),
        "RSI (14)": RSIStrategy(period=14, overbought=70, oversold=30),
        "Bollinger Bands (20, 2.0)": BollingerBandsStrategy(period=20, num_std=2.0),
    }

    # Run simulation for each strategy
    for strategy_name, strategy in strategies.items():
        logger.info("")
        logger.info(f"Testing Strategy: {strategy_name}")
        logger.info("-" * 50)

        result = SimulationResult()
        position = None  # Track current position
        trades: List[SimulatedTrade] = []

        for i, price in enumerate(prices):
            signal_result = strategy.calculate_signal(price)
            result.total_signals += 1

            if signal_result.signal == Signal.BUY:
                result.buy_signals += 1
                if position is None:
                    # Open long position
                    position = "LONG"
                    stop_loss = price - 0.0020  # 20 pips
                    take_profit = price + 0.0040  # 40 pips
                    trade = SimulatedTrade(
                        timestamp=datetime.now(),
                        instrument="EUR_USD",
                        side="BUY",
                        units=1000,
                        entry_price=price,
                        stop_loss=stop_loss,
                        take_profit=take_profit
                    )
                    trades.append(trade)
                    logger.info(
                        f"  Tick {i:3d} | BUY  @ {price:.5f} | "
                        f"SL: {stop_loss:.5f} | TP: {take_profit:.5f}"
                    )

            elif signal_result.signal == Signal.SELL:
                result.sell_signals += 1
                if position is None:
                    # Open short position
                    position = "SHORT"
                    stop_loss = price + 0.0020
                    take_profit = price - 0.0040
                    trade = SimulatedTrade(
                        timestamp=datetime.now(),
                        instrument="EUR_USD",
                        side="SELL",
                        units=1000,
                        entry_price=price,
                        stop_loss=stop_loss,
                        take_profit=take_profit
                    )
                    trades.append(trade)
                    logger.info(
                        f"  Tick {i:3d} | SELL @ {price:.5f} | "
                        f"SL: {stop_loss:.5f} | TP: {take_profit:.5f}"
                    )
            else:
                result.hold_signals += 1

            # Check if position hit SL or TP
            if position and trades:
                last_trade = trades[-1]
                if position == "LONG":
                    if price <= last_trade.stop_loss:
                        logger.info(f"  Tick {i:3d} | STOP LOSS HIT @ {price:.5f}")
                        position = None
                    elif price >= last_trade.take_profit:
                        logger.info(f"  Tick {i:3d} | TAKE PROFIT HIT @ {price:.5f}")
                        position = None
                elif position == "SHORT":
                    if price >= last_trade.stop_loss:
                        logger.info(f"  Tick {i:3d} | STOP LOSS HIT @ {price:.5f}")
                        position = None
                    elif price <= last_trade.take_profit:
                        logger.info(f"  Tick {i:3d} | TAKE PROFIT HIT @ {price:.5f}")
                        position = None

        # Print summary
        logger.info("")
        logger.info(f"  Strategy Summary for {strategy_name}:")
        logger.info(f"    Total ticks processed: {result.total_signals}")
        logger.info(f"    BUY signals: {result.buy_signals}")
        logger.info(f"    SELL signals: {result.sell_signals}")
        logger.info(f"    HOLD signals: {result.hold_signals}")
        logger.info(f"    Trades executed: {len(trades)}")

        # Reset strategy for next test
        strategy.clear_history()

    logger.info("")
    logger.info("=" * 60)
    logger.info("SIMULATION COMPLETE")
    logger.info("=" * 60)

    # Test RSI calculation
    logger.info("")
    logger.info("Testing RSI Calculation:")
    logger.info("-" * 50)
    rsi_strategy = RSIStrategy(period=5)
    test_prices = [1.1000, 1.1010, 1.1005, 1.1015, 1.1008, 1.1020, 1.1012]
    for i, p in enumerate(test_prices):
        rsi_strategy.calculate_signal(p)
        rsi = rsi_strategy.get_current_rsi()
        if rsi:
            logger.info(f"  Price: {p:.5f} | RSI: {rsi:.2f}")
        else:
            logger.info(f"  Price: {p:.5f} | RSI: Building data...")

    # Test Bollinger Bands calculation
    logger.info("")
    logger.info("Testing Bollinger Bands Calculation:")
    logger.info("-" * 50)
    bb_strategy = BollingerBandsStrategy(period=5, num_std=2.0)
    for i, p in enumerate(test_prices):
        bb_strategy.calculate_signal(p)
        bands = bb_strategy.get_current_bands()
        if bands:
            logger.info(
                f"  Price: {p:.5f} | "
                f"Lower: {bands.lower:.5f} | "
                f"Middle: {bands.middle:.5f} | "
                f"Upper: {bands.upper:.5f} | "
                f"%B: {bands.percent_b:.2%}"
            )
        else:
            logger.info(f"  Price: {p:.5f} | Bands: Building data...")

    logger.info("")
    logger.info("All simulation tests completed successfully!")
    return True


if __name__ == "__main__":
    success = run_simulation()
    sys.exit(0 if success else 1)

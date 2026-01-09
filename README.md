# OANDA Trading Bot

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/downloads/)
[![OANDA](https://img.shields.io/badge/OANDA-API%20v20-blue)](https://developer.oanda.com/rest-live-v20/introduction/)
[![Tests](https://img.shields.io/badge/tests-pytest-green)](https://pytest.org/)

An algorithmic trading bot for automated forex trading using the OANDA API. Features real-time price streaming, multiple trading strategies, comprehensive risk management, and detailed logging.

## Features

- **Real-time Price Streaming**: Live forex price data from OANDA
- **Multiple Trading Strategies**:
  - Moving Average (MA) Crossover
  - RSI (Relative Strength Index)
  - Bollinger Bands
- **Risk Management**:
  - Configurable stop-loss and take-profit
  - Maximum spread filtering
  - Position size limits
- **Trade Tracking**: Complete trade history with performance metrics
- **Comprehensive Logging**: File and console logging with timestamps
- **Graceful Shutdown**: Signal handlers for clean termination
- **Configuration Management**: Centralized configuration with validation

## Project Structure

```
oanda-trading-bot/
├── trading_bot.py        # Basic price streaming bot
├── enhanced_bot.py       # Full trading bot with strategies
├── config.py             # Configuration management
├── logger.py             # Logging utilities
├── strategies/           # Trading strategies module
│   ├── __init__.py
│   ├── base.py           # Base strategy interface
│   ├── ma_crossover.py   # Moving Average strategy
│   ├── rsi.py            # RSI strategy
│   └── bollinger_bands.py # Bollinger Bands strategy
├── tests/                # Unit tests
│   ├── test_config.py
│   ├── test_logger.py
│   ├── test_strategies.py
│   └── test_new_strategies.py
├── requirements.txt      # Python dependencies
├── pytest.ini            # Pytest configuration
├── .env.example          # Environment template
└── README.md
```

## Quick Start

### Prerequisites

- Python 3.8 or higher
- OANDA demo or live account
- API access credentials

### Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/oanda-trading-bot.git
cd oanda-trading-bot
```

2. Create and activate virtual environment:
```bash
python -m venv venv

# Windows
.\venv\Scripts\activate

# Unix/MacOS
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env with your OANDA credentials
```

### Environment Variables

```env
OANDA_API_KEY=your_api_key_here
OANDA_ACCOUNT_ID=your_account_id_here
OANDA_ENVIRONMENT=practice  # or 'live' for real trading
```

## Usage

### Basic Price Streamer

Stream real-time prices without trading:

```bash
python trading_bot.py
```

### Enhanced Trading Bot

Run the full trading bot with MA crossover strategy:

```bash
python enhanced_bot.py
```

## Trading Strategies

### Moving Average Crossover (Default)

Generates signals based on price crossing the moving average:
- **BUY**: Price crosses above MA
- **SELL**: Price crosses below MA

```python
from strategies import MACrossoverStrategy

strategy = MACrossoverStrategy(period=20)
result = strategy.calculate_signal(current_price)
```

### RSI Strategy

Uses Relative Strength Index to identify overbought/oversold conditions:
- **BUY**: RSI bounces from oversold (<30)
- **SELL**: RSI reverses from overbought (>70)

```python
from strategies import RSIStrategy

strategy = RSIStrategy(period=14, overbought=70, oversold=30)
result = strategy.calculate_signal(current_price)
```

### Bollinger Bands Strategy

Trades based on price position relative to the bands:
- **BUY**: Price bounces from lower band
- **SELL**: Price reverses from upper band

```python
from strategies import BollingerBandsStrategy

strategy = BollingerBandsStrategy(period=20, num_std=2.0)
result = strategy.calculate_signal(current_price)
```

## Configuration

Customize trading parameters in `config.py` or through environment:

```python
from config import TradingConfig

config = TradingConfig(
    instruments=["EUR_USD"],
    units=1000,              # Position size
    ma_period=20,            # MA period
    stop_loss_pips=20.0,     # Stop loss distance
    take_profit_pips=40.0,   # Take profit distance
    max_spread_pips=3.0,     # Maximum spread filter
)
```

### Available Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `instruments` | `["EUR_USD"]` | Trading pairs |
| `units` | `1000` | Position size (mini lot) |
| `ma_period` | `20` | Moving average period |
| `rsi_period` | `14` | RSI calculation period |
| `rsi_overbought` | `70.0` | RSI overbought threshold |
| `rsi_oversold` | `30.0` | RSI oversold threshold |
| `stop_loss_pips` | `20.0` | Stop loss in pips |
| `take_profit_pips` | `40.0` | Take profit in pips |
| `max_spread_pips` | `3.0` | Maximum allowed spread |
| `rate_limit_delay` | `0.5` | Delay between API calls |

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_strategies.py -v
```

## Logging

Logs are saved to the `logs/` directory with daily rotation:

```
logs/
├── enhanced_bot_20240115.log
├── price_streamer_20240115.log
└── ...
```

Log format:
```
2024-01-15 10:30:45 | INFO     | enhanced_bot | ORDER EXECUTED | BUY 1000 EUR_USD @ 1.08500
```

## Risk Management

### Built-in Safety Features

- **Demo Account Default**: Configured for practice environment
- **Stop-Loss/Take-Profit**: Automatic order protection
- **Spread Filter**: Skips trading during high spreads
- **Position Check**: Prevents duplicate positions
- **Rate Limiting**: Respects API rate limits
- **Graceful Shutdown**: Clean exit on SIGINT/SIGTERM

### Important Warnings

- **This bot is for educational purposes only**
- **Never trade with money you cannot afford to lose**
- **Always test thoroughly on a demo account first**
- **Past performance does not guarantee future results**

## API Reference

### EnhancedTradingBot

```python
from enhanced_bot import EnhancedTradingBot

bot = EnhancedTradingBot()

# Get open positions
positions = bot.get_open_positions()

# Place an order with risk management
bot.place_order(
    instrument="EUR_USD",
    units=1000,  # Positive for BUY, negative for SELL
    price=1.08500,
    stop_loss_pips=20.0,
    take_profit_pips=40.0
)

# Start trading
bot.stream_and_trade()

# Graceful stop
bot.stop()
```

### Strategy Interface

```python
from strategies import Strategy, Signal, StrategyResult

class CustomStrategy(Strategy):
    def minimum_prices_required(self) -> int:
        return 10

    def calculate_signal(self, price: float) -> StrategyResult:
        self.add_price(price)
        # Your logic here
        return StrategyResult(
            signal=Signal.BUY,
            confidence=0.8,
            reason="Custom condition met"
        )
```

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Run tests (`pytest`)
4. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
5. Push to the branch (`git push origin feature/AmazingFeature`)
6. Open a Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -r requirements.txt

# Run tests
pytest -v

# Check code style (if using)
flake8 .
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Disclaimer

This software is provided for educational and informational purposes only. It is not intended as financial advice. Trading forex involves substantial risk of loss and is not suitable for all investors. Before using this software with real money, you should be aware of all the risks associated with forex trading, and seek advice from an independent financial advisor if you have any doubts.

## Support

- Create an issue for bug reports
- Submit feature requests through issues
- Check documentation for common questions

## Changelog

### v2.0.0
- Added multiple trading strategies (RSI, Bollinger Bands)
- Implemented stop-loss and take-profit functionality
- Added comprehensive logging framework
- Added configuration management with validation
- Added graceful shutdown handling
- Added trade history and performance tracking
- Added unit tests with pytest
- Fixed MA crossover signal logic
- Removed unused dependencies

### v1.0.0
- Initial release with basic price streaming
- MA crossover strategy implementation

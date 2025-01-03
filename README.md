# 🤖 OANDA Trading Bot

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/downloads/)
[![OANDA](https://img.shields.io/badge/OANDA-API%20v20-blue)](https://developer.oanda.com/rest-live-v20/introduction/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

An advanced algorithmic trading bot for automated forex trading using the OANDA API. Features real-time price streaming, automated trading strategies, and comprehensive risk management.

## 🌟 Features

- 📊 Real-time forex price streaming
- 🔄 Moving Average (MA) crossover strategy
- 🤝 Automated trade execution
- 📈 Position management
- ⚡ Rate limit handling
- 🛡️ Comprehensive error handling
- 💼 Risk management controls

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- OANDA demo account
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

## 🤖 Available Bots

### 1. Basic Bot (trading_bot.py)
- Simple price streaming
- Real-time market monitoring
- No trading logic
```bash
python trading_bot.py
```

### 2. Enhanced Bot (enhanced_bot.py)
- Full trading capabilities
- MA crossover strategy
- Position management
- Risk controls
```bash
python enhanced_bot.py
```

## 📊 Trading Strategy

The enhanced bot implements a Moving Average (MA) crossover strategy:

- BUY Signal: Price crosses above MA
- SELL Signal: Price crosses below MA
- Position Size: 1000 units (mini lot)
- MA Period: 20 periods

## ⚙️ Configuration

Customize the bot by modifying these parameters in enhanced_bot.py:

```python
self.instruments = ['EUR_USD']  # Trading pairs
self.units = 1000              # Position size
self.ma_period = 20           # Moving average period
```

## 🛡️ Safety Features

- Demo account usage by default
- Position size limits
- Rate limit handling
- Comprehensive error handling
- Position checking before trades
- Automatic error recovery

## 📝 Logging

The bot provides detailed real-time output:
- Price updates
- Trading signals
- Order execution status
- Error messages
- Position changes

## ⚠️ Risk Warning

This bot is for educational purposes only. Never trade with money you cannot afford to lose. The bot uses a simple strategy and should be thoroughly tested before using real funds.

## 🔒 Security

- Never share API credentials
- Use .env for sensitive data
- Regular security updates
- Rate limit compliance
- Error handling for all API calls

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OANDA for their comprehensive API
- Python community for excellent tools
- Contributors and users of this project

## 📧 Support

- Create an issue for bug reports
- Submit feature requests through issues
- Check documentation for common questions

Remember to star ⭐ the repo if you find it useful!

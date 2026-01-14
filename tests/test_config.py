"""Tests for configuration management."""

import os
import pytest
from unittest.mock import patch

from config import OANDAConfig, TradingConfig, LoggingConfig, BotConfig, load_config


class TestOANDAConfig:
    """Tests for OANDA API configuration."""

    def test_default_environment(self):
        """Test default environment is 'practice'."""
        with patch.dict(os.environ, {
            "OANDA_API_KEY": "test_key",
            "OANDA_ACCOUNT_ID": "test_account"
        }, clear=True):
            config = OANDAConfig()
            assert config.environment == "practice"

    def test_validate_missing_api_key(self):
        """Test validation fails when API key is missing."""
        with patch.dict(os.environ, {
            "OANDA_ACCOUNT_ID": "test_account"
        }, clear=True):
            config = OANDAConfig()
            with pytest.raises(ValueError, match="OANDA_API_KEY"):
                config.validate()

    def test_validate_missing_account_id(self):
        """Test validation fails when account ID is missing."""
        with patch.dict(os.environ, {
            "OANDA_API_KEY": "test_key"
        }, clear=True):
            config = OANDAConfig()
            with pytest.raises(ValueError, match="OANDA_ACCOUNT_ID"):
                config.validate()

    def test_validate_invalid_environment(self):
        """Test validation fails with invalid environment."""
        with patch.dict(os.environ, {
            "OANDA_API_KEY": "test_key",
            "OANDA_ACCOUNT_ID": "test_account",
            "OANDA_ENVIRONMENT": "invalid"
        }, clear=True):
            config = OANDAConfig()
            with pytest.raises(ValueError, match="practice.*live"):
                config.validate()

    def test_validate_success(self):
        """Test validation succeeds with valid config."""
        with patch.dict(os.environ, {
            "OANDA_API_KEY": "test_key",
            "OANDA_ACCOUNT_ID": "test_account",
            "OANDA_ENVIRONMENT": "practice"
        }, clear=True):
            config = OANDAConfig()
            config.validate()  # Should not raise


class TestTradingConfig:
    """Tests for trading configuration."""

    def test_default_values(self):
        """Test default trading configuration values."""
        config = TradingConfig()

        assert config.instruments == ["EUR_USD"]
        assert config.units == 1000
        assert config.ma_period == 20
        assert config.rsi_period == 14
        assert config.rsi_overbought == 70.0
        assert config.rsi_oversold == 30.0
        assert config.stop_loss_pips == 20.0
        assert config.take_profit_pips == 40.0
        assert config.max_spread_pips == 3.0
        assert config.rate_limit_delay == 0.5

    def test_custom_values(self):
        """Test custom trading configuration values."""
        config = TradingConfig(
            instruments=["GBP_USD", "USD_JPY"],
            units=5000,
            ma_period=50,
            stop_loss_pips=30.0,
            take_profit_pips=60.0
        )

        assert config.instruments == ["GBP_USD", "USD_JPY"]
        assert config.units == 5000
        assert config.ma_period == 50
        assert config.stop_loss_pips == 30.0
        assert config.take_profit_pips == 60.0


class TestLoggingConfig:
    """Tests for logging configuration."""

    def test_default_values(self):
        """Test default logging configuration values."""
        config = LoggingConfig()

        assert config.level == "INFO"
        assert config.log_to_file is True
        assert config.log_dir == "logs"


class TestBotConfig:
    """Tests for combined bot configuration."""

    def test_default_initialization(self):
        """Test bot config initializes with defaults."""
        with patch.dict(os.environ, {
            "OANDA_API_KEY": "test_key",
            "OANDA_ACCOUNT_ID": "test_account"
        }, clear=True):
            config = BotConfig()

            assert isinstance(config.oanda, OANDAConfig)
            assert isinstance(config.trading, TradingConfig)
            assert isinstance(config.logging, LoggingConfig)

    def test_validate_calls_oanda_validate(self):
        """Test that validate calls OANDA config validation."""
        with patch.dict(os.environ, {}, clear=True):
            config = BotConfig()

            with pytest.raises(ValueError):
                config.validate()


class TestLoadConfig:
    """Tests for load_config function."""

    def test_load_config_success(self):
        """Test load_config returns valid configuration."""
        with patch.dict(os.environ, {
            "OANDA_API_KEY": "test_key",
            "OANDA_ACCOUNT_ID": "test_account",
            "OANDA_ENVIRONMENT": "practice"
        }, clear=True):
            config = load_config()

            assert isinstance(config, BotConfig)
            assert config.oanda.api_key == "test_key"
            assert config.oanda.account_id == "test_account"

    def test_load_config_missing_credentials(self):
        """Test load_config raises error with missing credentials."""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError):
                load_config()

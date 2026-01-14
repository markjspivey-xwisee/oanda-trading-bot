"""Tests for logging module."""

import logging
import os
import tempfile
from pathlib import Path

import pytest

from logger import setup_logger, get_logger


class TestSetupLogger:
    """Tests for logger setup."""

    def test_setup_logger_basic(self):
        """Test basic logger setup."""
        logger = setup_logger(name="test_basic", log_to_file=False)

        assert logger is not None
        assert logger.name == "test_basic"
        assert logger.level == logging.INFO

    def test_setup_logger_custom_level(self):
        """Test logger with custom level."""
        logger = setup_logger(
            name="test_level",
            level=logging.DEBUG,
            log_to_file=False
        )

        assert logger.level == logging.DEBUG

    def test_setup_logger_with_file(self):
        """Test logger with file output."""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = setup_logger(
                name="test_file",
                log_to_file=True,
                log_dir=tmpdir
            )

            # Log a message
            logger.info("Test message")

            # Check log file was created
            log_files = list(Path(tmpdir).glob("*.log"))
            assert len(log_files) == 1

    def test_setup_logger_creates_log_directory(self):
        """Test that logger creates log directory if it doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_dir = os.path.join(tmpdir, "new_logs")

            logger = setup_logger(
                name="test_create_dir",
                log_to_file=True,
                log_dir=log_dir
            )

            assert os.path.exists(log_dir)

    def test_setup_logger_no_duplicate_handlers(self):
        """Test that calling setup_logger twice doesn't add duplicate handlers."""
        logger1 = setup_logger(name="test_duplicate", log_to_file=False)
        handler_count = len(logger1.handlers)

        logger2 = setup_logger(name="test_duplicate", log_to_file=False)

        assert len(logger2.handlers) == handler_count
        assert logger1 is logger2


class TestGetLogger:
    """Tests for get_logger function."""

    def test_get_logger_creates_new(self):
        """Test get_logger creates new logger if doesn't exist."""
        logger = get_logger("test_new_logger")
        assert logger is not None
        assert logger.name == "test_new_logger"

    def test_get_logger_returns_existing(self):
        """Test get_logger returns existing logger."""
        setup_logger(name="test_existing", log_to_file=False)
        logger = get_logger("test_existing")

        assert logger.name == "test_existing"


class TestLoggerOutput:
    """Tests for logger output format."""

    def test_log_format(self, caplog):
        """Test log message format."""
        logger = setup_logger(name="test_format", log_to_file=False)

        with caplog.at_level(logging.INFO):
            logger.info("Test message")

        assert "Test message" in caplog.text

    def test_log_levels(self):
        """Test different log levels."""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = setup_logger(
                name="test_levels",
                level=logging.DEBUG,
                log_to_file=True,
                log_dir=tmpdir
            )

            logger.debug("Debug message")
            logger.info("Info message")
            logger.warning("Warning message")
            logger.error("Error message")

            # Read log file
            log_files = list(Path(tmpdir).glob("*.log"))
            content = log_files[0].read_text()

            assert "DEBUG" in content
            assert "INFO" in content
            assert "WARNING" in content
            assert "ERROR" in content

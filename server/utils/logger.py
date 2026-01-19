import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional, Dict, Any
from datetime import datetime

from .config import config


class JSONFormatter(logging.Formatter):
    """Custom formatter that outputs logs in a structured format."""

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "message": record.getMessage(),
        }

        # Add extra context if available
        if hasattr(record, "context"):
            log_data["context"] = record.context

        # Add exception info if available
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        import json
        return json.dumps(log_data)


class Logger:
    """Application logger with file and console handlers."""

    def __init__(self):
        self.logger = logging.getLogger("rustore-uploader")
        self.logger.setLevel(getattr(logging, config.LOG_LEVEL, logging.INFO))

        # Clear existing handlers
        self.logger.handlers.clear()

        # Console handler (human-readable)
        console_handler = logging.StreamHandler(sys.stdout)
        console_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)

        # File handler (JSON format with rotation)
        log_file = config.LOG_FILE
        log_file.parent.mkdir(parents=True, exist_ok=True)

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=3,
            encoding="utf-8"
        )
        file_handler.setFormatter(JSONFormatter())
        self.logger.addHandler(file_handler)

    def debug(self, message: str, context: Optional[Dict[str, Any]] = None):
        """Log debug message."""
        self._log(logging.DEBUG, message, context)

    def info(self, message: str, context: Optional[Dict[str, Any]] = None):
        """Log info message."""
        self._log(logging.INFO, message, context)

    def warning(self, message: str, context: Optional[Dict[str, Any]] = None):
        """Log warning message."""
        self._log(logging.WARNING, message, context)

    def error(self, message: str, context: Optional[Dict[str, Any]] = None, exc_info: bool = False):
        """Log error message."""
        self._log(logging.ERROR, message, context, exc_info)

    def _log(self, level: int, message: str, context: Optional[Dict[str, Any]] = None, exc_info: bool = False):
        """Internal log method."""
        extra = {"context": context} if context else {}
        self.logger.log(level, message, extra=extra, exc_info=exc_info)

    def get_logs(self, level: Optional[str] = None, limit: int = 100) -> list:
        """Retrieve logs from file."""
        logs = []
        log_file = config.LOG_FILE

        if not log_file.exists():
            return logs

        with open(log_file, "r", encoding="utf-8") as f:
            for line in f:
                if len(logs) >= limit:
                    break

                try:
                    import json
                    log_entry = json.loads(line.strip())

                    # Filter by level if specified
                    if level and log_entry.get("level") != level:
                        continue

                    logs.append(log_entry)
                except (json.JSONDecodeError, ValueError):
                    continue

        return logs


logger = Logger()

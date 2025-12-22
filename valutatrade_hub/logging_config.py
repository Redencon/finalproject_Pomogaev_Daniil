"""
Logging configuration for the valuta trade hub application.
"""

import json
import logging
import logging.handlers
from datetime import datetime
from pathlib import Path


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging."""
    
    def format(self, record):
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        
        # Add extra fields if they exist
        for attr in [
            'action', 'username', 'user_id', 'currency_code', 'amount',
            'rate', 'base', 'result', 'error_type', 'error_message', 'context'
        ]:
            if hasattr(record, attr):
                log_entry[attr] = getattr(record, attr)
            
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
            
        return json.dumps(log_entry, ensure_ascii=False)


def setup_logging(log_level=logging.INFO, debug=False):
    """
    Setup logging configuration with file rotation and JSON formatting.
    
    Args:
        log_level: Default logging level (INFO for production, DEBUG for debug)
        debug: Enable debug mode with more verbose logging
    """
    # Create logs directory if it doesn't exist
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    
    # Set debug level if requested
    if debug:
        log_level = logging.DEBUG
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        filename=logs_dir / "actions.log",
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(JSONFormatter())
    
    # Console handler for development
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    
    # Use simple format for console, JSON for file
    if debug:
        console_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    else:
        console_format = JSONFormatter()
    
    console_handler.setFormatter(console_format)
    
    # Add handlers to root logger
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    return root_logger


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance with the specified name."""
    return logging.getLogger(name)
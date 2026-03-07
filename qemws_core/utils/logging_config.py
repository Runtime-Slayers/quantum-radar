"""
Logging Configuration for QEMWS

Provides consistent logging across all QEMWS subsystems.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional


# Custom log levels
TRACE = 5
logging.addLevelName(TRACE, "TRACE")


class QEMWSFormatter(logging.Formatter):
    """Custom formatter for QEMWS logging"""
    
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'TRACE': '\033[90m',      # Gray
        'RESET': '\033[0m'
    }
    
    def __init__(self, use_colors: bool = True):
        super().__init__()
        self.use_colors = use_colors
        self.fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
        self.datefmt = "%Y-%m-%d %H:%M:%S"
    
    def format(self, record):
        if self.use_colors and sys.stdout.isatty():
            color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
            reset = self.COLORS['RESET']
            record.levelname = f"{color}{record.levelname}{reset}"
        
        formatter = logging.Formatter(self.fmt, self.datefmt)
        return formatter.format(record)


def setup_logging(
    level: int = logging.INFO,
    log_file: Optional[str] = None,
    use_colors: bool = True
) -> logging.Logger:
    """
    Setup QEMWS logging configuration
    
    Args:
        level: Logging level
        log_file: Optional file path for logging
        use_colors: Whether to use colors in console
        
    Returns:
        Root logger
    """
    # Get root QEMWS logger
    logger = logging.getLogger("QEMWS")
    logger.setLevel(level)
    
    # Remove existing handlers
    logger.handlers = []
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(QEMWSFormatter(use_colors))
    logger.addHandler(console_handler)
    
    # File handler
    if log_file:
        file_path = Path(log_file)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(file_path)
        file_handler.setLevel(level)
        file_handler.setFormatter(QEMWSFormatter(use_colors=False))
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a QEMWS subsystem logger
    
    Args:
        name: Subsystem name
        
    Returns:
        Logger instance
    """
    return logging.getLogger(f"QEMWS.{name}")


# Subsystem loggers
def get_quantum_logger() -> logging.Logger:
    """Get quantum subsystem logger"""
    return get_logger("quantum")


def get_metamaterial_logger() -> logging.Logger:
    """Get metamaterial subsystem logger"""
    return get_logger("metamaterial")


def get_lpi_logger() -> logging.Logger:
    """Get LPI subsystem logger"""
    return get_logger("lpi")


def get_tracking_logger() -> logging.Logger:
    """Get tracking subsystem logger"""
    return get_logger("tracking")


def get_network_logger() -> logging.Logger:
    """Get network subsystem logger"""
    return get_logger("network")


def get_signal_logger() -> logging.Logger:
    """Get signal processing logger"""
    return get_logger("signal")


# Log message helpers
def log_subsystem_init(logger: logging.Logger, subsystem: str):
    """Log subsystem initialization"""
    logger.info(f"Initializing {subsystem} subsystem...")


def log_subsystem_ready(logger: logging.Logger, subsystem: str):
    """Log subsystem ready"""
    logger.info(f"{subsystem} subsystem ready")


def log_performance(
    logger: logging.Logger,
    operation: str,
    duration_ms: float
):
    """Log performance metric"""
    logger.debug(f"{operation}: {duration_ms:.2f} ms")


def log_detection(
    logger: logging.Logger,
    target_id: str,
    range_m: float,
    azimuth_deg: float
):
    """Log target detection"""
    logger.info(f"Detection: {target_id} at {range_m/1000:.1f}km, {azimuth_deg:.1f}°")


def log_track_update(
    logger: logging.Logger,
    track_id: int,
    state: str
):
    """Log track state update"""
    logger.debug(f"Track {track_id}: {state}")


def log_threat(
    logger: logging.Logger,
    track_id: int,
    threat_level: str
):
    """Log threat assessment"""
    if threat_level in ['HIGH', 'CRITICAL']:
        logger.warning(f"THREAT: Track {track_id} assessed as {threat_level}")
    else:
        logger.info(f"Track {track_id} threat level: {threat_level}")


def log_network_message(
    logger: logging.Logger,
    message_type: str,
    destination: str
):
    """Log network message"""
    logger.debug(f"Network TX: {message_type} -> {destination}")

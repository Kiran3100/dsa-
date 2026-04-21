import logging
import sys


class Logger:
    """
    This class wraps Python's built-in logging module to provide
    a single, consistent 'Voice' for the DSAI framework.
    """
    _logger = None

    @classmethod
    def _initialize(cls):
        """Sets up the logger configuration once."""
        if cls._logger is None:
            cls._logger = logging.getLogger("DSAI_Framework")
            cls._logger.setLevel(logging.DEBUG)

            formatter = logging.Formatter(
                '%(asctime)s | %(levelname)s | %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )

            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(formatter)
            cls._logger.addHandler(console_handler)

    @classmethod
    def info(cls, message: str):
        """Use this for general progress updates."""
        cls._initialize()
        cls._logger.info(message)

    @classmethod
    def error(cls, message: str):
        """Use this when something breaks."""
        cls._initialize()
        cls._logger.error(f"❌ {message}")

    @classmethod
    def warning(cls, message: str):
        """Use this for alerts that don't stop the job."""
        cls._initialize()
        cls._logger.warning(f"⚠️ {message}")

    @classmethod
    def debug(cls, message: str):
        """Use this for detailed debug information."""
        cls._initialize()
        cls._logger.debug(f"🔍 {message}")

    @classmethod
    def get_logger(cls, name: str = None):
        """Compatibility function that returns the Logger class."""
        cls._initialize()
        return cls._logger
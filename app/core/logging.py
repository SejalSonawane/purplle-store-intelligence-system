"""
Centralised logging configuration.

Configures structlog / stdlib logging with JSON output for production
and pretty console output for local development.
"""


def setup_logging(debug: bool = False) -> None:
    """Initialise application logging."""
    ...

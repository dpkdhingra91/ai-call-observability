"""Thread-local correlation ID propagation."""

import logging
import threading

_local = threading.local()


def get_correlation_id() -> str:
    """Return the current thread's correlation ID, or '-' if unset."""
    return getattr(_local, "correlation_id", "-")


def set_correlation_id(cid: str) -> None:
    """Set the current thread's correlation ID. Call this from request middleware."""
    _local.correlation_id = cid


class CorrelationIdFilter(logging.Filter):
    """Logging filter that injects `correlation_id` onto every log record.

    Wire it up once at logger config time:

        handler = logging.StreamHandler()
        handler.addFilter(CorrelationIdFilter())
        handler.setFormatter(JsonFormatter())

    Then every log line gets the current thread's correlation ID (or '-').
    """

    def filter(self, record):
        record.correlation_id = get_correlation_id()
        return True

"""ai-call-observability — structured logging for LLM API calls.

Three pieces:

- `JsonFormatter` — single-line JSON log output ready for Loki / Datadog / CloudWatch.
- `CorrelationIdFilter` + `set_correlation_id` — thread-local correlation IDs
  attached to every log record. Pair with a request middleware.
- `@log_ai_call` decorator + `ai_call_context` context manager — wrap LLM API
  calls and log model, latency, tokens, and errors.

See README for setup.
"""

from .formatter import JsonFormatter
from .correlation import (
    CorrelationIdFilter,
    get_correlation_id,
    set_correlation_id,
)
from .ai_call import ai_call_context, log_ai_call

__all__ = [
    "JsonFormatter",
    "CorrelationIdFilter",
    "get_correlation_id",
    "set_correlation_id",
    "ai_call_context",
    "log_ai_call",
]
__version__ = "0.1.0"

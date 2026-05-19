"""JSON log formatter for AI-call telemetry.

Outputs one JSON object per log record, including any of the
well-known extra fields below if present. Plays nicely with
Loki / Datadog / CloudWatch ingestion.
"""

import json
import logging
import os
from datetime import datetime, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None  # type: ignore


# LOG_TZ env var controls the timezone in the `ts` field. Default UTC.
_LOG_TZ_NAME = os.environ.get("LOG_TZ", "UTC").strip()
if _LOG_TZ_NAME and _LOG_TZ_NAME.upper() != "UTC" and ZoneInfo is not None:
    try:
        _LOG_TZ = ZoneInfo(_LOG_TZ_NAME)
    except Exception:
        _LOG_TZ = timezone.utc
else:
    _LOG_TZ = timezone.utc


# Well-known extra fields the formatter copies onto the JSON output if set
# via `extra={"key": "val"}` or via `LogRecord` attributes.
_KNOWN_EXTRAS = (
    # HTTP request shape
    "method", "path", "status", "duration_ms", "user_id",
    # AI / LLM call shape
    "model", "provider", "tokens_in", "tokens_out", "ai_latency_ms",
    "ai_error", "endpoint",
)


class JsonFormatter(logging.Formatter):
    """One JSON object per log line.

    Always includes: ts, level, logger, msg, correlation_id.
    Conditionally includes any of the known LLM / HTTP fields if set.
    Exception info is captured under `exception`.

    Custom extra fields can be added by subclassing and extending
    `_KNOWN_EXTRAS`, or by passing them via `extra={...}` and reading
    them off the record in a subclass.
    """

    def format(self, record):
        now = datetime.now(_LOG_TZ)
        if _LOG_TZ is timezone.utc:
            ts_str = now.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        else:
            ts_str = now.strftime("%Y-%m-%dT%H:%M:%S.%f%z")

        log = {
            "ts": ts_str,
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "correlation_id": getattr(record, "correlation_id", "-"),
        }
        if record.exc_info and record.exc_info[0]:
            log["exception"] = self.formatException(record.exc_info)
        for key in _KNOWN_EXTRAS:
            val = getattr(record, key, None)
            if val is not None:
                log[key] = val
        return json.dumps(log, ensure_ascii=False, default=str)

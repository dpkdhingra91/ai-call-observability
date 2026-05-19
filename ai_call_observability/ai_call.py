"""Decorator + context manager for instrumenting LLM API calls."""

import functools
import logging
import time

ai_logger = logging.getLogger("ai_call")


def log_ai_call(provider: str = "openai", model: str = "unknown"):
    """Decorator that logs latency + errors of LLM API calls.

    Use when you don't need token counts (you'll get them in the next layer):

        @log_ai_call(provider="azure", model="gpt-4o-mini")
        def generate_feedback(prompt):
            return client.chat.completions.create(...)

    Each invocation emits one INFO log with extras:
      model, endpoint (= function name), ai_latency_ms, ai_error.

    Errors are re-raised — the decorator does not swallow them.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start = time.monotonic()
            error = None
            try:
                return func(*args, **kwargs)
            except Exception as exc:
                error = str(exc)
                raise
            finally:
                elapsed = round((time.monotonic() - start) * 1000)
                ai_logger.info(
                    f"AI call: {provider}/{model} -> {func.__name__}",
                    extra={
                        "provider": provider,
                        "model": model,
                        "endpoint": func.__name__,
                        "ai_latency_ms": elapsed,
                        "ai_error": error,
                    },
                )
        return wrapper
    return decorator


class ai_call_context:
    """Context manager that lets you record tokens after the call.

    Use when you have a Response object with `usage.prompt_tokens` etc.:

        with ai_call_context("azure", "gpt-4o-mini", endpoint="feedback") as ctx:
            response = client.chat.completions.create(...)
            ctx["tokens_in"] = response.usage.prompt_tokens
            ctx["tokens_out"] = response.usage.completion_tokens

    Emits one INFO log with extras:
      provider, model, endpoint, ai_latency_ms, tokens_in, tokens_out, ai_error.

    Exceptions raised inside the block are not suppressed.
    """

    def __init__(self, provider: str = "openai", model: str = "unknown", endpoint: str = ""):
        self.provider = provider
        self.model = model
        self.endpoint = endpoint
        self.data: dict = {}
        self.start: float | None = None

    def __enter__(self):
        self.start = time.monotonic()
        return self.data

    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = round((time.monotonic() - (self.start or time.monotonic())) * 1000)
        ai_logger.info(
            f"AI call: {self.provider}/{self.model} -> {self.endpoint}",
            extra={
                "provider": self.provider,
                "model": self.model,
                "endpoint": self.endpoint,
                "ai_latency_ms": elapsed,
                "tokens_in": self.data.get("tokens_in"),
                "tokens_out": self.data.get("tokens_out"),
                "ai_error": str(exc_val) if exc_val else None,
            },
        )
        return False  # don't suppress

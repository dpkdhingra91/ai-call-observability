# ai-call-observability

Structured logging for LLM API calls. Wraps OpenAI / Anthropic / Azure / any-provider calls with latency + token telemetry, JSON output, and correlation IDs for distributed tracing.

Three small components, no third-party runtime deps, ~150 lines total.

## Install

```bash
pip install ai-call-observability
```

## Setup (once)

```python
import logging
from ai_call_observability import JsonFormatter, CorrelationIdFilter

handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
handler.addFilter(CorrelationIdFilter())

logging.getLogger().setLevel(logging.INFO)
logging.getLogger().addHandler(handler)
```

Now every log line is a single-line JSON object with `ts`, `level`, `logger`, `msg`, `correlation_id`, plus any known LLM/HTTP extras.

## Instrument LLM calls — two flavors

### Flavor 1: `@log_ai_call` decorator (no token counts)

```python
from openai import OpenAI
from ai_call_observability import log_ai_call

client = OpenAI()

@log_ai_call(provider="openai", model="gpt-4o-mini")
def summarize(text: str) -> str:
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": f"Summarize: {text}"}],
    )
    return resp.choices[0].message.content
```

Each call emits:
```json
{"ts":"2026-05-19T18:55:32.123Z","level":"INFO","logger":"ai_call","msg":"AI call: openai/gpt-4o-mini -> summarize","correlation_id":"req-abc123","provider":"openai","model":"gpt-4o-mini","endpoint":"summarize","ai_latency_ms":847,"ai_error":null}
```

### Flavor 2: `ai_call_context` (with token counts)

```python
from ai_call_observability import ai_call_context

def summarize(text: str) -> str:
    with ai_call_context("openai", "gpt-4o-mini", endpoint="summarize") as ctx:
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": f"Summarize: {text}"}],
        )
        ctx["tokens_in"] = resp.usage.prompt_tokens
        ctx["tokens_out"] = resp.usage.completion_tokens
        return resp.choices[0].message.content
```

Adds `tokens_in` and `tokens_out` to the log line.

## Correlation IDs across requests

Set the correlation ID once per request (in middleware) — every subsequent log line on that thread carries it automatically.

### Django middleware

```python
import uuid
from ai_call_observability import set_correlation_id

class CorrelationIdMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        cid = request.headers.get("X-Correlation-Id") or uuid.uuid4().hex[:12]
        set_correlation_id(cid)
        response = self.get_response(request)
        response["X-Correlation-Id"] = cid
        return response
```

### FastAPI middleware

```python
from fastapi import Request
from ai_call_observability import set_correlation_id

@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    cid = request.headers.get("X-Correlation-Id") or uuid.uuid4().hex[:12]
    set_correlation_id(cid)
    response = await call_next(request)
    response.headers["X-Correlation-Id"] = cid
    return response
```

## Sample log output (multi-call request)

```json
{"ts":"2026-05-19T18:55:31.001Z","level":"INFO","logger":"http","msg":"POST /summarize","correlation_id":"req-abc123","method":"POST","path":"/summarize","status":200,"duration_ms":2154}
{"ts":"2026-05-19T18:55:32.123Z","level":"INFO","logger":"ai_call","msg":"AI call: openai/gpt-4o-mini -> classify","correlation_id":"req-abc123","provider":"openai","model":"gpt-4o-mini","endpoint":"classify","ai_latency_ms":318,"tokens_in":47,"tokens_out":12}
{"ts":"2026-05-19T18:55:32.987Z","level":"INFO","logger":"ai_call","msg":"AI call: openai/gpt-4o -> summarize","correlation_id":"req-abc123","provider":"openai","model":"gpt-4o","endpoint":"summarize","ai_latency_ms":847,"tokens_in":312,"tokens_out":89}
```

Grep by `correlation_id` to trace every LLM call in a request. Sum `ai_latency_ms` and `tokens_*` per request for cost dashboards.

## Custom extras

The formatter copies any of these known keys onto the JSON if set via `extra={...}`:

```
method, path, status, duration_ms, user_id,
model, provider, tokens_in, tokens_out, ai_latency_ms, ai_error, endpoint
```

To add your own, edit `_KNOWN_EXTRAS` in `formatter.py` or subclass `JsonFormatter`.

## LOG_TZ env var

Default timestamps are UTC. Set `LOG_TZ=Asia/Dubai` (or any [IANA zone](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones)) for local dev.

## License

MIT — see [LICENSE](LICENSE).

---

*Extracted from the production voice stack of [AI Interview Agents](https://www.aiinterviewagents.com) — an AI voice interviewer that runs real two-way spoken interviews and screens candidates at scale.*

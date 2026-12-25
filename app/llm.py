import json
import math
import os

import httpx

from app import trace

URL = "https://api.groq.com/openai/v1/chat/completions"
UNDERSTAND_MODEL = "openai/gpt-oss-20b"
WRITE_MODEL = "openai/gpt-oss-120b"
# Dollars per million tokens, in and out. https://console.groq.com/docs/models, 2026-12-23
PRICES = {
    UNDERSTAND_MODEL: (0.17, 0.36),
    WRITE_MODEL: (0.33, 0.71),
    "openai/gpt-oss-safeguard-20b": (0.17, 0.36),
    "qwen/qwen3.8-27b": (0.80, 4.00),
}


class Unavailable(Exception):
    """The model did not give a usable answer. Its text never holds the message or the key."""

    @property
    def trace_text(self) -> str:
        return str(self)


class RateLimited(Unavailable):
    """Groq's minute or day limit is used up."""

    def __init__(self, seconds: int):
        super().__init__(f"HTTP 429, free again in {seconds} s")
        self.seconds = seconds


def cost(model: str, usage: dict) -> float:
    price_in, price_out = PRICES[model]
    return (usage["in"] * price_in + usage["out"] * price_out) / 1_000_000


def complete_json(
    name: str, model: str, system: str, user: str, max_tokens: int, timeout: float = 20, effort: str = "low"
) -> tuple[dict, dict]:
    """One JSON answer, and the tokens it used as {"in": ..., "out": ...}. Traced under the name."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    with trace.step(name, "generation", model=model, input=messages) as span:
        answer, usage = _ask(model, messages, max_tokens, timeout, effort)
        span.update(
            output=answer,
            usage_details={"input": usage["in"], "output": usage["out"]},
            cost_details={"total": cost(model, usage)},
        )
    return answer, usage


def _ask(model: str, messages: list[dict], max_tokens: int, timeout: float = 20, effort: str = "low") -> tuple[dict, dict]:
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        raise Unavailable("GROQ_API_KEY is not set")
    body = {
        "model": model,
        "messages": messages,
        "response_format": {"type": "json_object"},
        "max_completion_tokens": max_tokens,
        "reasoning_effort": effort,
        "temperature": 0,
    }
    try:
        response = httpx.post(URL, headers={"Authorization": f"Bearer {key}"}, json=body, timeout=timeout)
        if response.status_code == 400 and "json_validate_failed" in response.text:
            # The model wrote broken JSON. Asked again, it mostly does not.
            response = httpx.post(URL, headers={"Authorization": f"Bearer {key}"}, json=body, timeout=timeout)
        if response.status_code == 429:
            raise RateLimited(math.ceil(float(response.headers.get("retry-after", 60))))
        response.raise_for_status()
        got = response.json()
        answer = json.loads(got["choices"][0]["message"]["content"])
        usage = {"in": got["usage"]["prompt_tokens"], "out": got["usage"]["completion_tokens"]}
    except httpx.HTTPStatusError as error:
        raise Unavailable(f"HTTP {error.response.status_code}") from error
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as error:
        raise Unavailable(type(error).__name__) from error
    if not isinstance(answer, dict):
        raise Unavailable("not a JSON object")
    return answer, usage

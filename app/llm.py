import json
import os

import httpx

URL = "https://api.groq.com/openai/v1/chat/completions"
UNDERSTAND_MODEL = "openai/gpt-oss-20b"


class Unavailable(Exception):
    """The model did not give a usable answer."""


def complete_json(model: str, system: str, user: str, max_tokens: int) -> tuple[dict, dict]:
    """One JSON answer, and the tokens it used as {"in": ..., "out": ...}."""
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        raise Unavailable("GROQ_API_KEY is not set")
    try:
        response = httpx.post(
            URL,
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "response_format": {"type": "json_object"},
                "max_completion_tokens": max_tokens,
                "reasoning_effort": "low",
                "temperature": 0,
            },
            timeout=20,
        )
        response.raise_for_status()
        body = response.json()
        answer = json.loads(body["choices"][0]["message"]["content"])
        usage = {"in": body["usage"]["prompt_tokens"], "out": body["usage"]["completion_tokens"]}
    except httpx.HTTPStatusError as error:
        raise Unavailable(f"HTTP {error.response.status_code}") from error
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as error:
        raise Unavailable(type(error).__name__) from error
    if not isinstance(answer, dict):
        raise Unavailable("not a JSON object")
    return answer, usage

"""Every draft leaves one Langfuse trace. Emails and phone numbers are masked before anything is sent (NFR-3, NFR-4)."""

import logging
import os
from contextlib import contextmanager

from langfuse import Langfuse

from app.masking import mask

log = logging.getLogger("uvicorn.error")

_client: Langfuse | None = None


def start(**options) -> None:
    """Connect to Langfuse. Without its two keys, or if it fails, the app works and leaves no traces."""
    global _client
    _client = None
    if not (os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY")):
        log.warning("LANGFUSE_PUBLIC_KEY or LANGFUSE_SECRET_KEY is not set, so drafts leave no traces")
        return
    try:
        _client = Langfuse(mask=lambda *, data, **_: masked(data), **options)
    except Exception as error:
        log.error("tracing is off: %s", type(error).__name__)


def stop() -> None:
    """Send what is still waiting."""
    if _client:
        _client.shutdown()


def masked(data):
    """The same data without emails and phone numbers in any text, however deep."""
    if isinstance(data, str):
        return mask(data)[0]
    if isinstance(data, dict):
        return {masked(key): masked(value) for key, value in data.items()}
    if isinstance(data, list | tuple):
        return [masked(value) for value in data]
    return data


class NoStep:
    def update(self, **_):
        pass


@contextmanager
def step(name: str, as_type: str = "span", **fields):
    """One timed stage of a draft. Stages opened inside it are nested. Only input, output and metadata are masked."""
    if _client is None:
        yield NoStep()
        return
    problem = None
    with _client.start_as_current_observation(name=name, as_type=as_type, **fields) as span:
        try:
            yield span
        except Exception as error:
            # Caught here so that its text, which may hold a host or a message, is not recorded.
            span.update(level="ERROR", status_message=getattr(error, "trace_text", type(error).__name__))
            problem = error
    if problem:
        raise problem

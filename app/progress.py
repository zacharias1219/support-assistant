"""Which step a draft is at, so that the page can show it while Meera waits (FR-37). Held in memory, only while it runs."""

from contextlib import contextmanager
from contextvars import ContextVar
from uuid import UUID

_steps: dict[UUID, str] = {}
_mine: ContextVar[UUID | None] = ContextVar("progress", default=None)


@contextmanager
def track(id: UUID | None):
    """Keep the steps of one draft under the id that the page chose. Without an id nothing is kept."""
    token = _mine.set(id)
    try:
        yield
    finally:
        _mine.reset(token)
        _steps.pop(id, None)


def now(step: str) -> None:
    if (id := _mine.get()) is not None:
        _steps[id] = step


def read(id: UUID) -> str | None:
    return _steps.get(id)

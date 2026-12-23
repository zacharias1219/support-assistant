import logging
import time
from pathlib import Path

from fastembed import TextEmbedding

MODEL = "BAAI/bge-small-en-v1.5"
DIMENSION = 384

log = logging.getLogger("uvicorn.error")


def load() -> TextEmbedding:
    started = time.perf_counter()
    model = TextEmbedding(MODEL)
    log.info(
        "embedding model loaded: %s, %.1f s, memory %s",
        MODEL, time.perf_counter() - started, memory_used(),
    )
    return model


def memory_used() -> str:
    try:
        status = Path("/proc/self/status").read_text()
    except OSError:  # Windows and macOS have no /proc; the host is Linux
        return "unknown MB"
    kb = next(int(line.split()[1]) for line in status.splitlines() if line.startswith("VmRSS"))
    return f"{kb // 1024} MB"

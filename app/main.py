import hashlib
import hmac
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import db, embedding, facts, llm, trace
from app.search import search
from app.understand import understand
from app.write import write_checked

WEB = Path(__file__).parent.parent / "web" / "dist"

log = logging.getLogger("uvicorn.error")


def passcode() -> str:
    return os.environ.get("APP_PASSCODE", "")


def session_token() -> str:
    """Derived from the passcode, so changing the passcode logs everyone out."""
    return hmac.new(passcode().encode(), b"session", hashlib.sha256).hexdigest()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not passcode():
        raise RuntimeError("Set APP_PASSCODE before starting the app")
    app.state.facts, app.state.unconfirmed = facts.load()
    app.state.embedder = embedding.load()
    trace.start()
    yield
    trace.stop()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def require_passcode(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and path != "/api/login":
        cookie = request.cookies.get("session", "")
        if not hmac.compare_digest(cookie.encode(), session_token().encode()):
            return JSONResponse({"detail": "Passcode needed"}, status_code=401)
    return await call_next(request)


class Login(BaseModel):
    passcode: str


@app.post("/api/login")
def login(body: Login, request: Request, response: Response):
    if not hmac.compare_digest(body.passcode.encode(), passcode().encode()):
        raise HTTPException(401, "Wrong passcode")
    https = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
    response.set_cookie("session", session_token(), httponly=True, samesite="strict", secure=https)
    return {"ok": True}


@app.get("/api/session")
def session():
    return {"ok": True}


class Message(BaseModel):
    message: str = Field(min_length=1, max_length=10_000, pattern=r"\S")


@app.post("/api/draft")
def draft(body: Message, request: Request):
    with trace.step("draft", "chain", input=body.message) as span:
        answer = make_draft(body, request)
        span.update(output=answer["draft"], metadata={"seconds": answer["seconds"], "cost": answer["cost"]})
    return answer


def make_draft(body: Message, request: Request) -> dict:
    state = request.app.state
    started = time.perf_counter()
    queries, understand_tokens = understand(body.message)
    understood = time.perf_counter()
    try:
        with trace.step("search", "retriever", input=queries) as span, db.connect() as conn:
            pieces = search(conn, state.embedder, queries)
            span.update(output=[{key: piece[key] for key in ("id", "source", "date")} for piece in pieces])
    except psycopg.Error as error:
        log.error("search failed: %s", type(error).__name__)
        raise HTTPException(503, "The knowledge base is unavailable, so nothing was drafted. Your message is still here.")
    searched = time.perf_counter()
    try:
        written, write_tokens = write_checked(body.message, pieces, state.facts, state.unconfirmed)
    except llm.RateLimited as error:
        log.warning("write failed: %s", error)
        raise HTTPException(429, "Groq's limit is used up.", headers={"Retry-After": str(error.seconds)})
    except llm.Unavailable as error:
        log.error("write failed: %s", error)
        raise HTTPException(503, "Drafting is unavailable, so nothing was drafted. Your message is still here.")
    return {
        "queries": queries,
        "pieces": pieces,
        "draft": written,
        "facts": {c["id"]: state.facts[c["id"]] for c in written["citations"] if c["id"] in state.facts},
        "seconds": {
            "understand": understood - started,
            "search": searched - understood,
            "write": time.perf_counter() - searched,
        },
        "tokens": {"understand": understand_tokens, "write": write_tokens},
        "cost": llm.cost(llm.UNDERSTAND_MODEL, understand_tokens) + llm.cost(llm.WRITE_MODEL, write_tokens),
    }


@app.get("/health")
def health():
    return {"ok": True}


# Last, because it answers every path the routes above did not.
app.mount("/", StaticFiles(directory=WEB, html=True, check_dir=False))

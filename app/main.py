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

from app import db, embedding
from app.search import search
from app.understand import understand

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
    app.state.embedder = embedding.load()
    yield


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


@app.post("/api/pieces")
def pieces(body: Message, request: Request):
    started = time.perf_counter()
    queries, tokens = understand(body.message)
    understood = time.perf_counter()
    try:
        with db.connect() as conn:
            found = search(conn, request.app.state.embedder, queries)
    except psycopg.Error as error:
        log.error("search failed: %s", type(error).__name__)
        raise HTTPException(503, "The knowledge base is unavailable. Your message is still here, so try again.")
    return {
        "queries": queries,
        "pieces": found,
        "seconds": {"understand": understood - started, "search": time.perf_counter() - understood},
        "tokens": tokens,
    }


@app.get("/health")
def health():
    return {"ok": True}


# Last, because it answers every path the routes above did not.
app.mount("/", StaticFiles(directory=WEB, html=True, check_dir=False))

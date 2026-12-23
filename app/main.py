import hashlib
import hmac
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import embedding

WEB = Path(__file__).parent.parent / "web" / "dist"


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


@app.get("/health")
def health():
    return {"ok": True}


# Last, because it answers every path the routes above did not.
app.mount("/", StaticFiles(directory=WEB, html=True, check_dir=False))

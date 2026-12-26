import contextvars
import hashlib
import hmac
import json
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

import psycopg
from fastapi import BackgroundTasks, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError

from app import accounts, bar, contradictions, conversations, db, embedding, facts, gate, handover, llm, progress, proposals, slack, trace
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
    db.close()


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


KEPT = "Your message is still here."


@contextmanager
def store(problem: str):
    """A connection to the store. When it fails, the page gets the problem in words."""
    try:
        with db.connection() as conn:
            yield conn
    except psycopg.Error as error:
        log.error("store failed: %s", type(error).__name__)
        raise HTTPException(503, problem) from error


class Message(BaseModel):
    message: str = Field(min_length=1, max_length=10_000, pattern=r"\S")
    conversation: UUID | None = None  # none starts a new conversation
    email: str = Field(default="", max_length=320)  # the customer's, typed by Meera; without it no account is checked
    workspace: str | None = Field(default=None, max_length=50)  # her choice, when the email has several
    progress: UUID | None = None  # the page's own id, to ask which step the draft is at


@app.post("/api/draft")
def draft(body: Message, request: Request):
    conversation = body.conversation or uuid4()
    with progress.track(body.progress), trace.step("draft", "chain", input=body.message) as span:
        result = make_draft(body, request)
        if "choose" in result:  # nothing is drafted until Meera picks a workspace
            span.update(output="asked which workspace")
            return result
        span.update(output=result["draft"], metadata={"seconds": result["seconds"], "cost": result["cost"]})
        trace_id = trace.current()
    try:
        with db.connection() as conn:
            turn = conversations.save(conn, conversation, body.message, result, trace_id)
    except psycopg.Error as error:
        log.error("draft not saved: %s", type(error).__name__)
        turn = None  # the page shows the draft and says that it is not saved
    return {"id": turn, "conversation": conversation, "result": result}


@app.get("/api/progress/{id}")
def draft_progress(id: UUID):
    return {"step": progress.read(id)}


def make_draft(body: Message, request: Request) -> dict:
    state = request.app.state
    unavailable = f"The knowledge base is unavailable, so nothing was drafted. {KEPT}"
    earlier = []
    if body.conversation:
        with store(unavailable) as conn:
            earlier = conversations.history(conn, body.conversation)
    started = time.perf_counter()
    progress.now("Reading the message")
    with ThreadPoolExecutor(1) as beside:  # the gate and the understand step do not need each other
        asked = beside.submit(contextvars.copy_context().run, gate.decide, body.message)
        queries, first, understand_tokens, each = understand(body.message, earlier)
        gated, gate_tokens = asked.result()
    understood = time.perf_counter()
    progress.now("Checking the account")
    account = accounts.check(gated, first, body.email, body.workspace, body.message)
    if account["status"] == "choose":
        return {"choose": account["workspaces"]}
    looked = time.perf_counter()
    investigation = account.get("investigation")
    problems = [{"question": query, "needs": needs} for query, needs in zip(queries, each)]
    progress.now("Searching the knowledge base")
    with trace.step("search", "retriever", input=queries) as span, store(unavailable) as conn:
        pieces = search(conn, state.embedder, queries)
        span.update(output=[{key: piece[key] for key in ("id", "source", "date")} for piece in pieces])
    searched = time.perf_counter()
    progress.now("Writing the reply")
    try:
        written, write_tokens = write_checked(
            body.message, pieces, state.facts, state.unconfirmed, earlier, first, investigation, problems
        )
    except llm.RateLimited as error:
        log.warning("write failed: %s", error)
        raise HTTPException(429, "Groq's limit is used up.", headers={"Retry-After": str(error.seconds)}) from error
    except llm.Unavailable as error:
        log.error("write failed: %s", error)
        raise HTTPException(503, f"Drafting is unavailable, so nothing was drafted. {KEPT}") from error
    return {
        "gate": gated,
        "account": account,
        "queries": queries,
        "problems": problems,
        "pieces": pieces,
        "draft": written,
        "handover": handover.summary(written, account, body.message),
        "facts": {c["id"]: state.facts[c["id"]] for c in written["citations"] if c["id"] in state.facts},
        "seconds": {
            "understand": understood - started,
            "account": looked - understood,
            "search": searched - looked,
            "write": time.perf_counter() - searched,
        },
        "tokens": {"gate": gate_tokens, "understand": understand_tokens, "write": write_tokens},
        "cost": llm.cost(gate.GATE_MODEL, gate_tokens)
        + llm.cost(llm.UNDERSTAND_MODEL, understand_tokens)
        + llm.cost(llm.WRITE_MODEL, write_tokens)
        + written["claims_cost"]
        + (investigation["cost"] if investigation else 0),
    }


@app.get("/api/conversations")
def list_conversations():
    with store("Past conversations are unavailable.") as conn:
        return conversations.latest(conn)


@app.get("/api/conversations/{conversation}")
def read_conversation(conversation: UUID):
    with store("Past conversations are unavailable.") as conn:
        found = conversations.turns(conn, conversation)
    if not found:
        raise HTTPException(404, "This conversation does not exist.")
    return found


class Finished(BaseModel):
    finished: bool


@app.put("/api/conversations/{conversation}/finished")
def finish_conversation(conversation: UUID, body: Finished):
    with store("This was not saved. Try again.") as conn:
        found = conversations.finish(conn, conversation, body.finished)
    if not found:
        raise HTTPException(404, "This conversation does not exist.")
    return {"ok": True}


class Feedback(BaseModel):
    rating: Literal["good", "bad", "sent something else", "harmful"]
    reason: str = Field(default="", max_length=2_000)
    sent: str | None = Field(default=None, max_length=10_000)


@app.post("/api/turns/{turn}/feedback")
def rate(turn: UUID, body: Feedback, request: Request):
    sent = (body.sent or "").strip() or None
    with store("The feedback was not saved. Try again.") as conn:
        found = conversations.rate(conn, turn, body.rating, body.reason.strip(), sent)
        if found:
            proposals.make(conn, turn, request.app.state.facts)
    if not found:
        raise HTTPException(404, "This draft does not exist.")
    trace.rate(found[0], str(turn), body.rating, f"{body.reason.strip()}\n\nSent: {sent or 'not given'}".strip())
    return {"ok": True}


@app.get("/api/proposals")
def list_proposals():
    with store("The proposals are unavailable.") as conn:
        return proposals.latest(conn)


class Decision(BaseModel):
    state: Literal["accepted", "rejected", "waiting"]


@app.put("/api/proposals/{turn}")
def decide_proposal(turn: UUID, body: Decision, request: Request):
    with store("This was not saved. Try again.") as conn:
        found = proposals.decide(conn, request.app.state.embedder, turn, body.state)
    if not found:
        raise HTTPException(404, "This proposal does not exist.")
    return {"ok": True}


@app.get("/api/contradictions")
def list_contradictions(request: Request):
    with store("The cards are unavailable.") as conn:
        return contradictions.search(conn, request.app.state.facts)


@app.get("/api/bar")
def show_bar():
    with store("The numbers are unavailable.") as conn:
        return bar.measure(conn)


@app.get("/api/scores")
def show_scores():
    return json.loads((Path(__file__).parent / "scores.json").read_text(encoding="utf-8"))


@app.post("/slack/events")
async def slack_event(request: Request, later: BackgroundTasks):
    """Slack signs each request, so this needs no passcode. It must answer within 3 seconds, so the draft comes later."""
    config = slack.settings()
    if not config:
        raise HTTPException(404)
    body = await request.body()
    signed = request.headers.get("x-slack-request-timestamp", ""), request.headers.get("x-slack-signature", "")
    if not slack.genuine(config["SLACK_SIGNING_SECRET"], *signed, body, slack.now()):
        raise HTTPException(401, "Not signed by Slack")
    envelope = json.loads(body)
    if envelope.get("type") == "url_verification":
        return {"challenge": envelope["challenge"]}
    message = slack.wanted(envelope, config)
    if message:
        later.add_task(answer_slack, config, envelope["event_id"], message, request)
    return {"ok": True}


def answer_slack(config: dict, event_id: str, message: dict, request: Request) -> None:
    try:
        with db.connection() as conn:
            if not slack.first_time(conn, event_id):
                return
        made = draft(Message(message=message["text"], conversation=message["conversation"]), request)
        with db.connection() as conn:
            measured = bar.measure(conn)
        slack.deliver(config, message, made["result"], measured)
    except HTTPException as error:
        slack.failed(config, str(error.detail))
    except ValidationError:
        slack.failed(config, "it is longer than 10,000 characters.")
    except psycopg.Error as error:
        slack.failed(config, f"the store failed ({type(error).__name__}).")
    except slack.Refused as error:
        log.error("slack refused: %s", error)
        slack.failed(config, f"Slack refused ({error}).")


@app.get("/health")
def health():
    return {"ok": True}


# Last, because it answers every path the routes above did not.
app.mount("/", StaticFiles(directory=WEB, html=True, check_dir=False))

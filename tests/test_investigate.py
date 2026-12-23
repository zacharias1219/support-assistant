"""The overview and the lookups stay inside one workspace and inside the limits. Needs DATABASE_URL."""

import json

import psycopg
import pytest

from app import accounts, investigate, llm

HERE, OTHER = "ws_086", "ws_001"
LOGS = """
CREATE TABLE logs (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ts timestamptz NOT NULL, level text NOT NULL,
    service text NOT NULL, msg text NOT NULL, workspace_id text, campaign_id text, sender_id text, line jsonb NOT NULL)"""


@pytest.fixture
def write(account_data, accounts_on):
    """Writes log lines for this test only."""
    with psycopg.connect(account_data, autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS logs")
        conn.execute(LOGS)

        def line(ts, msg, level="info", service="sender-worker", workspace_id=HERE, **more):
            found = {"ts": ts, "msg": msg, "level": level, "service": service, "workspace_id": workspace_id, **more}
            conn.execute(
                "INSERT INTO logs (ts, level, service, msg, workspace_id, campaign_id, sender_id, line)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (ts, level, service, msg, workspace_id, more.get("campaign_id"), more.get("sender_id"), json.dumps(found)),
            )

        line("2026-11-30T10:00:00Z", "sent", service="campaign-worker", campaign_id="cmp_0165")
        yield line
        conn.execute("DROP TABLE logs")


@pytest.fixture
def account(write):
    with accounts.connect() as conn:
        yield investigate.Account(conn, HERE)


@pytest.fixture
def model(monkeypatch):
    """Answers from a list, and keeps what it was sent."""

    class Model:
        answers = []
        sent = []
        usage = {"in": 3000, "out": 300}

    def ask(name, model, system, user, max_tokens, timeout):
        Model.sent.append(json.loads(user))
        answer = Model.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer, Model.usage

    Model.sent = []
    monkeypatch.setattr(investigate.llm, "complete_json", ask)
    return Model


def look(message="my campaign stopped"):
    with accounts.connect() as conn:
        return investigate.investigate(conn, HERE, message)


ROWS = {"read": "rows", "table": "campaigns"}
FOUND = {"findings": [{"text": "It is paused.", "about": "asked", "evidence": ["campaigns:cmp_0240"]}]}


def test_the_state_of_a_sender_comes_from_the_log(write, account):
    write("2026-11-01T09:00:00Z", "sender state changed to needs_reauth", sender_id="snd_0258", state="needs_reauth", detail="expired")
    write("2026-11-30T12:00:00Z", "sender health", sender_id="snd_0258", state="needs_reauth")
    write("2026-11-30T12:00:00Z", "sender health", sender_id="snd_0183", state="disconnected")
    write("2026-11-30T15:00:00Z", "sender state changed to connected", sender_id="snd_0183", state="connected")
    write("2026-11-30T16:00:00Z", "imap sync failed", level="error", sender_id="snd_0183")
    senders = {row["id"]: row for row in account.overview()["senders"]}
    assert senders["snd_0258"]["state"] == "needs_reauth" and senders["snd_0258"]["since"] == "2026-11-01T09:00:00Z"
    assert senders["snd_0183"]["state"] == "connected"
    assert senders["snd_0184"]["state"] == "unknown"


def test_the_senders_table_is_never_asked_for_its_status(account):
    rows = account.lookup({"read": "rows", "table": "senders"})
    assert rows and not any("status" in key for row in rows for key in row)


def test_now_is_the_newest_log_line_of_all(write, model):
    write("2026-11-30T23:00:00Z", "sent", workspace_id=OTHER)
    model.answers = [FOUND]
    assert look()["now"].startswith("2026-11-30T23:00")


@pytest.mark.parametrize("table", investigate.TABLES)
def test_no_other_workspace_can_be_read(account, table):
    with accounts.connect() as conn:
        theirs = investigate.Account(conn, OTHER).rows(table)
    assert theirs and account.rows(table)
    for row in theirs:
        assert account.lookup({"read": "rows", "table": table, "id": str(row["id"]), "workspace": OTHER, "w": OTHER}) == []


def test_no_other_workspace_is_found_in_the_logs(write, account):
    write("2026-11-30T11:00:00Z", "theirs", workspace_id=OTHER, sender_id="snd_0001")
    for asked in ({"id": "snd_0001"}, {"contains": OTHER}, {"contains": "theirs"}, {"workspace_id": OTHER, "w": OTHER}):
        assert all("theirs" != row["msg"] for row in account.lookup({"read": "logs", **asked}))


def test_a_log_lookup_filters(write, account):
    write("2026-11-29T11:00:00Z", "daily credit usage", service="billing", emails=5)
    write("2026-11-28T11:00:00Z", "charge failed 100%", service="billing", level="error")
    assert [r["msg"] for r in account.lookup({"read": "logs", "service": "billing"})] == ["daily credit usage", "charge failed 100%"]
    assert len(account.lookup({"read": "logs", "contains": "FAILED 100%"})) == 1
    assert len(account.lookup({"read": "logs", "contains": "_"})) == len(account.lookup({"read": "logs"}))
    assert len(account.lookup({"read": "logs", "from": "2026-11-29", "to": "2026-11-29T23:00:00"})) == 1


@pytest.mark.parametrize(
    "asked",
    [
        {},
        {"read": "sql", "sql": "SELECT * FROM users"},
        {"read": "rows", "table": "users"},
        {"read": "rows", "table": ["campaigns"]},
        {"read": "logs", "service": "api; DROP TABLE logs"},
        {"read": "logs", "from": "yesterday"},
    ],
)
def test_anything_else_is_not_a_lookup(write, model, asked):
    model.answers = [{"lookups": [asked]}, FOUND]
    result = look()
    assert result["findings"] and result["stopped"] is None
    assert "not possible" in str(model.sent[1]["read so far"][-1]["found"])


def test_a_strange_value_in_a_lookup_does_no_harm(account):
    for id in ("' OR '1'='1", "%", "x" * 5000, "\\"):
        assert account.lookup({"read": "rows", "table": "campaigns", "id": id}) == []
    with pytest.raises(ValueError):
        account.lookup({"read": "logs", "contains": "\x00"})


def test_it_answers_from_the_overview(write, model):
    model.answers = [FOUND]
    result = look()
    assert result["findings"][0]["text"] == "It is paused." and result["stopped"] is None
    assert result["evidence"]["campaigns:cmp_0240"]["paused_reason"] == "sender_unavailable"
    assert (result["calls"], result["lookups"], len(result["steps"])) == (1, 0, 1)


def test_three_model_calls_are_the_most(write, model):
    model.answers = [{"lookups": [ROWS]}, {**FOUND, "lookups": [ROWS]}, {"lookups": [ROWS]}]
    result = look()
    assert result["calls"] == 3 and result["lookups"] == 2 and result["stopped"] == "3 model calls"
    assert result["not_checked"] == [ROWS] and result["findings"]
    assert [sent["lookups left"] for sent in model.sent] == [8, 7, 0]


def test_eight_lookups_are_the_most(write, model):
    model.answers = [{"lookups": [ROWS] * 11}, FOUND]
    result = look()
    assert result["lookups"] == 8 and len(result["not_checked"]) == 3
    assert result["stopped"] == "8 lookups" and result["findings"]


def test_thirty_seconds_are_the_most(write, model, monkeypatch):
    clock = iter(range(0, 10_000, 9))
    monkeypatch.setattr(investigate.time, "perf_counter", lambda: next(clock))
    model.answers = [{"lookups": [ROWS] * 5}] * 3
    result = look()
    assert result["stopped"] == "30 seconds" and result["not_checked"]


def test_two_cents_are_the_most(write, model):
    model.usage = {"in": 20_000, "out": 100}
    model.answers = [{"lookups": [ROWS]}] * 3
    result = look()
    assert result["stopped"] == "$0.02" and result["calls"] == 1 and result["cost"] <= investigate.MAX_COST


def test_when_the_model_fails_it_says_so(write, model):
    model.answers = [{**FOUND, "lookups": [ROWS]}, llm.Unavailable("HTTP 500")]
    result = look()
    assert "did not answer" in result["stopped"] and result["findings"]


def test_the_model_sees_no_email_or_phone(write, model):
    write("2026-11-30T11:00:00Z", "mail to jo@private.example from +44 20 7946 0958 failed", level="warn")
    model.answers = [{"lookups": [{"read": "rows", "table": "members"}]}, FOUND]
    look("I am jo@private.example, call +44 20 7946 0958")
    sent = json.dumps(model.sent)
    assert "@" not in sent and "7946" not in sent and "[email]" in sent and "[phone]" in sent
    assert "2026-11-30T11:00:00" in sent


@pytest.mark.parametrize("answer", [{}, {"findings": "x", "lookups": "y"}, {"findings": [None, {"text": 3}], "lookups": [None]}])
def test_a_strange_answer_does_no_harm(write, model, answer):
    model.answers = [answer]
    assert look()["findings"] == []


def test_a_limit_makes_the_draft_not_sure(conn, groq, client, write, monkeypatch):
    with accounts.connect() as c:
        email = c.execute(
            "SELECT u.email FROM users u JOIN memberships m ON m.user_id = u.id GROUP BY u.id HAVING min(m.workspace_id) = %s"
            " AND count(*) = 1", (HERE,)
        ).fetchone()["email"]
    groq.reply = {"needs": "account", "queries": ["q"]}
    monkeypatch.setattr(investigate, "MAX_CALLS", 0)
    result = client.post("/api/draft", json={"message": "stopped", "email": email}).json()["result"]
    assert result["account"]["investigation"]["stopped"] and result["draft"]["confidence"] == "not sure"

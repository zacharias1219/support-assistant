"""The email finds the customer, and nothing is read before the gate allows and Meera has chosen. Needs DATABASE_URL."""

import psycopg
import pytest

from app import accounts

LOOKED = {"findings": [], "unknown": "", "stopped": None, "paused": [], "now": "2026-11-30", "cost": 0}
SEVERAL = "ops@northwind-sales.example"


@pytest.fixture
def one(account_data):
    """An email with one workspace, and that workspace."""
    with psycopg.connect(account_data) as conn:
        return conn.execute(
            "SELECT min(u.email), min(m.workspace_id) FROM users u JOIN memberships m ON m.user_id = u.id"
            " GROUP BY u.id HAVING count(*) = 1 ORDER BY 1 LIMIT 1"
        ).fetchone()


def ask(client, email="", **more):
    return client.post("/api/draft", json={"message": "nothing is sending", "email": email, **more}).json()


@pytest.fixture(autouse=True)
def about_the_account(groq, monkeypatch):
    monkeypatch.setattr(accounts, "investigate", lambda *_: LOOKED)
    groq.reply = {"needs": "account", "queries": ["campaign does not send"]}


def test_one_workspace_is_found(conn, client, accounts_on, one):
    email, workspace = one
    account = ask(client, f"  {email.upper()} ")["result"]["account"]
    assert account["status"] == "found" and account["workspace"]["id"] == workspace


def test_several_workspaces_are_a_question_and_no_draft(conn, groq, client, accounts_on):
    answer = ask(client, SEVERAL)
    assert {(w["name"], w["plan"]) for w in answer["choose"]} == {
        ("Northwind Sales", "starter"),
        ("Northwind EMEA", "growth"),
        ("Northwind Partners", "starter"),
        ("Northwind Recruiting", "growth"),
    }
    assert "result" not in answer and "nothing is sending" not in str(client.get("/api/conversations").json())
    picked = answer["choose"][0]
    account = ask(client, SEVERAL, workspace=picked["id"])["result"]["account"]
    assert account["status"] == "found" and account["workspace"] == picked


def test_the_choice_must_be_one_of_the_customers_own(conn, client, accounts_on, one):
    assert "choose" in ask(client, SEVERAL, workspace=one[1])
    assert ask(client, one[0], workspace="ws_117")["result"]["account"]["workspace"]["id"] == one[1]


@pytest.mark.parametrize("email", ["ops@northwind-sales.exampl", "%", "ops@northwind-sales.example' OR '1'='1", "northwind"])
def test_a_similar_email_is_never_tried(conn, client, accounts_on, email):
    assert ask(client, email)["result"]["account"] == {"status": "unknown email"}


@pytest.mark.parametrize(
    ("gate", "needs", "email", "status"),
    [
        ("refuse", "account", SEVERAL, "refused"),
        ("maybe", "account", SEVERAL, "refused"),
        ("allow", "kb", SEVERAL, "not needed"),
        ("allow", "ops", SEVERAL, "not needed"),
        ("allow", None, SEVERAL, "unclear"),
        ("allow", "account", " ", "no email"),
    ],
)
def test_nothing_is_read_before_it_may_be(conn, groq, client, monkeypatch, gate, needs, email, status):
    def touched():
        raise AssertionError("account data was touched")

    monkeypatch.setattr(accounts, "connect", touched)
    groq.gate = {"decision": gate, "reason": "Because."}
    groq.reply = {"needs": needs, "queries": ["q"]}
    result = ask(client, email)["result"]
    assert result["account"] == {"status": status} and result["draft"]["reply"]


def test_when_the_account_data_is_down_there_is_still_a_draft(conn, client, monkeypatch):
    for url in (None, "postgresql://assistant_ro:x@localhost:1/none"):
        if url:
            monkeypatch.setenv("ACCOUNTS_READONLY_URL", url)
        result = ask(client, SEVERAL)["result"]
        assert result["account"] == {"status": "unavailable"} and result["draft"]["reply"]


def test_the_connection_cannot_write(accounts_on):
    with accounts.connect() as conn, pytest.raises(psycopg.errors.ReadOnlySqlTransaction):
        conn.execute("DELETE FROM events")


def test_the_email_is_not_stored(conn, client, accounts_on, one):
    turn = ask(client, one[0])
    assert one[0] not in str(client.get(f"/api/conversations/{turn['conversation']}").json())

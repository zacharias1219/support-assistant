import logging

import pytest
from fastapi.testclient import TestClient

from app import embedding, main

PASSCODE = "right-code-for-tests"


@pytest.fixture
def loads(monkeypatch):
    calls = []

    class FakeModel:
        def __init__(self, name):
            calls.append(name)

    monkeypatch.setattr(embedding, "TextEmbedding", FakeModel)
    monkeypatch.setenv("APP_PASSCODE", PASSCODE)
    return calls


@pytest.fixture
def client(loads):
    with TestClient(main.app) as c:
        yield c


def test_wrong_passcode_says_only_wrong_passcode(client):
    r = client.post("/api/login", json={"passcode": "nope"})
    assert (r.status_code, r.json()) == (401, {"detail": "Wrong passcode"})
    assert client.get("/api/session").status_code == 401


def test_right_passcode_opens_the_app(client):
    assert client.post("/api/login", json={"passcode": PASSCODE}).status_code == 200
    assert client.get("/api/session").status_code == 200


def test_non_ascii_passcode_is_just_wrong(client):
    assert client.post("/api/login", json={"passcode": "sésame"}).status_code == 401


def test_every_api_path_is_closed_without_the_passcode(client):
    for path in ("/api/session", "/api/anything-added-later"):
        assert client.get(path).status_code == 401
    for path in ("/docs", "/openapi.json"):
        assert client.get(path).status_code == 404


def test_a_made_up_cookie_does_not_work(client):
    client.cookies.set("session", "made-up")
    assert client.get("/api/session").status_code == 401


def test_changing_the_passcode_logs_everyone_out(client, monkeypatch):
    client.post("/api/login", json={"passcode": PASSCODE})
    monkeypatch.setenv("APP_PASSCODE", "a-new-code")
    assert client.get("/api/session").status_code == 401


def test_cookie_is_hidden_from_scripts_and_https_only_behind_the_host(client):
    plain = client.post("/api/login", json={"passcode": PASSCODE}).headers["set-cookie"]
    https = client.post(
        "/api/login", json={"passcode": PASSCODE}, headers={"x-forwarded-proto": "https"}
    ).headers["set-cookie"]
    assert "HttpOnly" in plain and "SameSite=strict" in plain and "Secure" not in plain
    assert "Secure" in https


def test_app_refuses_to_start_without_a_passcode(loads, monkeypatch):
    monkeypatch.setenv("APP_PASSCODE", "")
    with pytest.raises(RuntimeError, match="APP_PASSCODE"):
        with TestClient(main.app):
            pass


def test_model_loads_once_and_the_log_shows_memory_but_no_passcode(loads, caplog):
    caplog.set_level(logging.INFO)
    with TestClient(main.app) as c:
        c.post("/api/login", json={"passcode": PASSCODE})
        c.get("/health")
        c.get("/health")
    assert loads == [embedding.MODEL]
    assert "embedding model loaded" in caplog.text and "MB" in caplog.text
    assert PASSCODE not in caplog.text


def test_the_page_is_served_and_carries_no_passcode(client):
    r = client.get("/")
    assert r.status_code == 200 and '<div id="root">' in r.text
    assert PASSCODE not in r.text

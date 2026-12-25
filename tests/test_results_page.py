"""The Results page shows the saved scoring runs, not numbers typed by hand (FR-38, AC-25). Needs DATABASE_URL."""

import json

from evals import publish


def test_the_page_matches_the_saved_scoring_runs(client):
    assert client.get("/api/scores").json() == publish.scores() == json.loads(publish.OUT.read_text(encoding="utf-8"))


def test_every_final_score_is_on_the_page():
    saved = {path.stem.removeprefix("heldout-") for path in (publish.run.ROOT / "evals" / "results").glob("heldout-*.jsonl")}
    assert saved == {version for _, _, version in publish.RUNS}


def test_every_case_has_one_grade():
    for score in publish.scores():
        assert score["cases"] == sum(score["grades"].values()) == 50


def test_the_scores_need_the_passcode(client):
    client.cookies.clear()
    assert client.get("/api/scores").status_code == 401

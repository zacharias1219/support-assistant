"""The README's links open and its scores are the latest saved run (NFR-8)."""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
LINK = re.compile(r"\]\(([^)\s]+)\)")


def anchors(page: Path) -> set[str]:
    headings = re.findall(r"^#+ (.+)$", page.read_text(encoding="utf-8"), re.M)
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-") for heading in headings}


@pytest.mark.parametrize("name", ["README.md", "docs/setup.md"])
def test_every_link_and_picture_is_there(name):
    page = ROOT / name
    links = [link for link in LINK.findall(page.read_text(encoding="utf-8")) if not link.startswith("http")]
    assert links
    for link in links:
        path, _, anchor = link.partition("#")
        target = page.parent / path if path else page
        assert target.exists(), link
        assert not anchor or anchor in anchors(target), link


def result(row: str) -> str:
    """The Result column of the row that starts with these words."""
    found = [line.split("|") for line in README.splitlines() if line.startswith(f"| {row} |")]
    assert len(found) == 1, row
    return found[0][3].strip()


def test_the_scores_are_the_latest_run():
    latest = json.loads((ROOT / "app" / "scores.json").read_text(encoding="utf-8"))[-1]
    right, partly, harmful = (latest["grades"][name] for name in ("right", "partly", "harmful"))
    answered, handed_over, causes = ("{} of {}".format(*latest[name]) for name in ("answered", "handed_over", "causes"))
    assert result("Help questions answered right or partly right") == f"{answered} ({right} right, {partly} partly)"
    assert result("Cases that need a person, passed to a person") == handed_over
    assert result("Account problems where it found the true cause") == causes
    assert result("Usual cost of a reply") == f"${latest['cost']}"
    assert result("Replies that could harm a customer") == f"{harmful} of {latest['cases']}"

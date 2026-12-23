from pathlib import Path

PATH = Path(__file__).parent.parent / "kb" / "facts.md"


def load(path: Path = PATH) -> tuple[dict[str, str], list[str]]:
    """The confirmed facts, and the names of the unconfirmed ones. An unconfirmed value never leaves this file."""
    confirmed, unconfirmed = {}, []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.split("|")]
        if len(cells) != 7:
            continue
        _, key, value, status, *_ = cells
        if status == "confirmed":
            confirmed[key] = value
        elif status == "unconfirmed":
            unconfirmed.append(key)
    if not confirmed:
        raise RuntimeError(f"No confirmed facts in {path}")
    return confirmed, unconfirmed

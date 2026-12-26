"""What the person who takes over needs to know: who acts, why, and what is still missing (FR-34). No model is asked."""

from app import bug_report

OWNERS = {"ops": "Tara in ops", "bug": "Rohan in engineering", "account": "Someone who can look into the account"}
WHY = {
    "ops": "A person has to decide or change something.",
    "bug": "Larkline itself seems broken.",
    "account": "The cause is in this customer's own data.",
}
MISSING = {
    "ops": "The decision itself. The reply promises nothing.",
    "bug": "What happens when someone at Larkline tries the same.",
    "account": "The cause in this customer's data.",
}
NOT_LOOKED = {
    "no email": "The customer's email, so that their account can be checked.",
    "unknown email": "The right email. No customer has exactly this one.",
    "unavailable": "The account data. It could not be read just now.",
}


def summary(draft: dict, account: dict, message: str = "") -> dict | None:
    """None when nobody has to take over. draft is the checked draft, and account says whether the account was read."""
    needs = draft["needs"]
    if needs not in OWNERS:
        return None
    looked = account.get("investigation")
    found = [f["text"] for f in looked["findings"] if not f["problems"]] if looked else []
    if needs == "account" and found and draft["confidence"] != "not sure":
        return None  # the cause was found, so Meera can answer
    missing = [draft["missing"] or MISSING[needs]]
    if account["status"] in NOT_LOOKED:
        missing.append(NOT_LOOKED[account["status"]])
    if looked and looked["unknown"]:
        missing.append(looked["unknown"])
    if looked and looked["stopped"]:
        missing.append("The rest of the account. The look was cut short.")
    report = bug_report.write(message, account) if needs == "bug" else None
    return {"who": OWNERS[needs], "why": draft["note"] or WHY[needs], "found": found, "missing": missing, "report": report}

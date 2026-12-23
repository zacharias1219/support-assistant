"""Five plain-code checks on every draft (FR-8, FR-9), and one on what was found in an account (FR-26). No model is asked."""

import re
from datetime import date

PRICE_CHANGE = date(2026, 9, 1)
OLD_PRICE_FACT = "plan.growth.price_change_existing"
OLD_PRICE = 99.0

NAMES = ("Sources were found", "Quotes are exact", "No promises", "Amounts come from cited facts", "Something is cited")

FINDINGS = "Findings cite what was read"

NUMBER = r"\d[\d,]*(?:\.\d+)?"
AMOUNT = re.compile(rf"(?:\$|\busd)\s?({NUMBER})|({NUMBER})\s?(?:dollars|usd)\b", re.I)
SUM = re.compile(rf"\$\s?{NUMBER}\s*[x×*+]\s*\$?\d", re.I)

COUNT = r"(?:\d+|an?|one|two|three|four|five|six|seven|ten)"
DAY = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
WITHIN = re.compile(rf"\b(?:within|in the next) (?:{COUNT} )?(?:(?:business|working) )?(?:minute|hour|day|week|month)s?\b", re.I)
PROMISES = re.compile(
    rf"\bguarantee[ds]?\b|\b(?:i|we) promise\b|\bby (?:the )?(?:{DAY}|tomorrow|tonight|today|end of|next week)\b"
    r"|\b(?:we|i)(?: will|'ll) (?:refund|fix)\b|\bwill (?:be|get) (?:fixed|refunded)\b"
    r"|\byou(?: will|'ll) (?:get|receive) (?:a|your|the)(?: full)? (?:refund|money)\b|\bback up by\b"
    r"|\b(?:once|when|as soon as) (?:that|it|this)(?:'s| is| has been) (?:done|fixed|resolved|sorted|completed?)\b"
    r"|\b(?:we|i|team|someone)\b[^.!?]*\b(?:get|have) (?:it|this|that|you|your \w+) (?:back|fixed|resolved|sorted|working)\b",
    re.I,
)

MONTHS = "january february march april may june july august september october november december".split()
MONTH = "|".join(f"{m[:3]}(?:{m[3:]})?" if m != "september" else "sept?(?:ember)?" for m in MONTHS if m != "may")
SUBSCRIBED = re.compile(
    r"\b(?:signed up|subscribed|joined|started (?:on|with)|bought|upgraded|(?:customers?|subscribers?|growth|paying) (?:since|for)"
    r"|been (?:on|with|a|paying|subscribed))\b",
    re.I,
)
OTHER_PLAN = re.compile(r"\b(?:starter|agency|trial)\b", re.I)
WHEN = re.compile(
    rf"\b(?P<iso>20\d\d-\d\d(?:-\d\d)?)\b"
    rf"|\b(?P<month>{MONTH}|(?:(?<=in )|(?<=since )|(?<=from )|(?<=last ))may)\b(?: \d{{1,2}}(?:st|nd|rd|th)?\b)?(?:,? (?P<year>20\d\d))?"
    r"|\b(?P<ago>\d+|a|one|two|three|four|five|six|seven|eight|nine|ten) (?P<unit>month|year)s?\b"
    r"|\b(?P<last_year>last year)\b|\b(?:in|since|from) (?P<only_year>20\d\d)\b",
    re.I,
)
WORDS = "a one two three four five six seven eight nine ten".split()


def plain(text: str) -> str:
    """The same text with one kind of quote mark, hyphen and space. Its length does not change."""
    return text.translate(str.maketrans("’‘“”‑–\u00a0\u202f", "''\"\"--  "))


def exact(quote: str, text: str) -> str | None:
    """The words of the source that the quote repeats. Only line breaks, typography and bold or code marks may differ."""
    words = [re.escape(word) for word in re.split(r"[\s*`]+", plain(quote)) if word]
    match = re.search(r"[\s*`]+".join(words), plain(text)) if words else None
    return text[match.start() : match.end()] if match else None


def named_right(citation: dict, sources: dict[str, str]) -> dict:
    """The citation, with the source its quote really comes from when the writer named another one."""
    quote, named = citation["quote"], sources.get(citation["id"], "")
    if exact(quote, named) or len(quote.split()) < 4:  # a few words could come from anywhere
        return citation
    return {**citation, "id": next((i for i, text in sources.items() if exact(quote, text)), citation["id"])}


def amounts(text: str) -> set[float]:
    return {float((a or b).replace(",", "")) for a, b in AMOUNT.findall(text)}


def subscribed_before_the_price_change(message: str, today: date) -> bool:
    """True only when one sentence names a start and a time before 2026-09-01. When in doubt, False."""
    return any(
        _start(found, today) < (PRICE_CHANGE.year, PRICE_CHANGE.month)
        for sentence in re.split(r"[.!?\n]+", message)
        if SUBSCRIBED.search(sentence) and not OTHER_PLAN.search(sentence)
        for found in WHEN.finditer(sentence)
    )


def _start(found: re.Match, today: date) -> tuple[int, int]:
    """The year and month that a match of WHEN stands for."""
    if found["iso"]:
        return int(found["iso"][:4]), int(found["iso"][5:7])
    if found["month"]:
        month = next(i for i, name in enumerate(MONTHS, 1) if name.startswith(found["month"][:3].lower()))
        this_year = today.year if month <= today.month else today.year - 1
        return int(found["year"] or this_year), month
    if found["ago"]:
        word = found["ago"].lower()
        count = int(word) if word.isdigit() else max(1, WORDS.index(word))
        months = today.year * 12 + today.month - 1 - count * (12 if found["unit"].lower() == "year" else 1)
        return months // 12, months % 12 + 1
    if found["last_year"]:
        return today.year - 1, 12
    return int(found["only_year"]), 12


def unsupported(evidence: list[str], read: dict[str, dict]) -> list[str]:
    """What is wrong with a finding's evidence: every source must have been read in this same investigation."""
    if not evidence:
        return ["a finding cites nothing that was read"]
    return [f"“{source}” was not read in this account" for source in evidence if source not in read]


def check(draft: dict, message: str, sources: dict[str, str], facts: dict[str, str], today: date) -> dict[str, list[str]]:
    """What is wrong with the draft, for each check. An empty list is a pass. sources holds the pieces and the facts."""
    reply, citations = plain(draft["reply"]), draft["citations"]
    cited_facts = {c["id"]: facts[c["id"]] for c in citations if c["id"] in facts}
    old_customer = subscribed_before_the_price_change(message, today)

    missing = [f"“{c['id']}” is not a source of this draft" for c in citations if c["id"] not in sources]
    inexact = [
        f"“{c['quote']}” is not in {c['id']}"
        for c in citations
        if c["id"] in sources and exact(c["quote"], sources[c["id"]]) is None
    ]

    promises = [found[0] for found in PROMISES.finditer(reply)]
    known = " ".join(facts.values()).lower()
    promises += [found[0] for found in WITHIN.finditer(reply) if found[0].lower() not in known]

    money = [f"“{found[0]}” is a calculation" for found in SUM.finditer(reply)]
    in_cited, in_any = amounts(" ".join(cited_facts.values())), amounts(" ".join(facts.values()))
    for amount in sorted(amounts(reply)):
        if amount not in in_cited:
            where = "a fact, but the reply does not cite it" if amount in in_any else "no confirmed fact"
            money.append(f"${amount:g} is in {where}")
    if not old_customer and (OLD_PRICE_FACT in cited_facts or OLD_PRICE in amounts(reply)):
        money.append("the $99 price is only for a customer who says they subscribed before 2026-09-01")

    uncited = [] if citations or draft["confidence"] == "not sure" else ["the reply cites nothing"]
    promised = [f"“{words}” is a promise" for words in promises]
    return dict(zip(NAMES, (missing, inexact, promised, money, uncited)))

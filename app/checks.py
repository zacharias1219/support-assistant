"""Six plain-code checks on every draft (FR-8, FR-9), and one on what was found in an account (FR-26). No model is asked."""

import re
from datetime import date
from difflib import SequenceMatcher

PRICE_CHANGE = date(2026, 9, 1)
OLD_PRICE_FACT = "plan.growth.price_change_existing"
OLD_PRICE = 99.0

NAMES = ("Sources were found", "Quotes are exact", "No promises", "Amounts come from cited facts", "Something is cited", "Resume fits")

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
    r"|\b(?:we|i|team|someone)\b[^.!?]*\b(?:get|have) (?:it|this|that|you|your \w+) (?:back|fixed|resolved|sorted|working)\b"
    # "ops will verify you and reset the 2FA", but not "ops will look into whether they can refund the charge"
    r"|\b(?:we|i|who|they|team|ops|someone)(?: will|'ll)\b(?:(?!whether|\bif\b)[^.!?])*?"
    r"\b(?:reset|restore|re-?activate|refund|extend|merge|correct|unlock) (?:the|your|you|it|this|that|them)\b"
    # "ops will also ensure the invoice shows the right name"
    r"|\b(?:we|i|who|they|team|ops|someone)(?: will|'ll) (?:\w+ )?(?:ensure|make sure|see to it)\b",
    re.I,
)

# "then the campaign will resume sending": another cause may be left, so nobody knows that
PROMISES_SENDING = re.compile(
    r"\b(?:campaigns?|sending|sends|emails|invites|it|they) will (?:then |automatically )?(?:resume|continue|restart|start again)\b", re.I
)
RECONNECT = re.compile(r"\bre-?connect", re.I)

RESUME = re.compile(r"\b(?:press|click|hit|select|use) (?:on )?[*\"'`]*resume\b", re.I)
RUNNING = re.compile(r"\b(?:shows?|says?|still|is|are|as|status|marked) (?:still |as )?[\"']?running\b", re.I)

LOOKED = re.compile(
    r"\b(?:i|we)(?: can|'ve| have)?(?: also| just)? (?:see|checked|looked (?:at|into)|reviewed|found)\b(?! no\b)", re.I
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
WORD = re.compile(r"\w+(?:'\w+)?")
NOT = ("no", "not", "never", "none", "without", "cannot", "only")
WORDS = "a one two three four five six seven eight nine ten".split()


def plain(text: str) -> str:
    """The same text with one kind of quote mark, hyphen and space. Its length does not change."""
    return text.translate(str.maketrans("’‘“”‑–\u00a0\u202f", "''\"\"--  "))


def exact(quote: str, text: str) -> str | None:
    """The words of the source that the quote repeats. Only line breaks, typography and bold or code marks may differ."""
    words = [re.escape(word) for word in re.split(r"[\s*`]+", plain(quote)) if word]
    match = re.search(r"[\s*`]+".join(words), plain(text)) if words else None
    return text[match.start() : match.end()] if match else None


def nearly(quote: str, text: str) -> str | None:
    """The stretch of the source that the quote repeats with small slips: a table bar or a word left out or changed. Every
    number and every "not" must be the same. None when nothing is close enough."""
    wanted = _words(quote)
    if len(wanted) < 4:
        return None
    spots = list(WORD.finditer(plain(text)))
    there = [spot[0].lower() for spot in spots]
    best, score = None, 0.85
    for size in range(max(4, len(wanted) - 2), len(wanted) + max(2, len(wanted) // 4) + 1):
        for start in range(len(there) - size + 1):
            part = there[start : start + size]
            if part[0] != wanted[0] or _must_match(part) != _must_match(wanted):
                continue
            alike = SequenceMatcher(None, wanted, part, autojunk=False).ratio()
            if alike > score:
                best, score = (spots[start].start(), spots[start + size - 1].end()), alike
    return text[best[0] : best[1]] if best else None


def _words(text: str) -> list[str]:
    return [found[0].lower() for found in WORD.finditer(plain(text))]


def _must_match(words: list[str]) -> list[str]:
    return sorted(word for word in words if word[0].isdigit() or word in NOT or word.endswith("n't"))


def sourced(citation: dict, sources: dict[str, str], facts: dict[str, str]) -> dict:
    """The citation with the source's own words. The writer often copies with a small slip, and the slip is not the
    customer's problem. What cannot be found in the source stays as it is, and fails its check."""
    citation = named_right(citation, sources)
    quote, id = citation["quote"], citation["id"]
    if id in facts and exact(quote, facts[id]) is None:
        return {**citation, "quote": facts[id]}  # a fact is one statement, so all of it is the quote
    return {**citation, "quote": _found(quote, sources.get(id, "")) or quote}


def _found(quote: str, text: str) -> str | None:
    """The source's own words for a quote. Of a quote joined with "...", every part must be there, and the longest stays."""
    parts = [part for part in re.split(r"\.{3,}|…", quote) if WORD.search(part)]
    found = [exact(part, text) or nearly(part, text) for part in parts]
    return max(found, key=len) if found and all(found) else None


def priced(citations: list[dict], reply: str, facts: dict[str, str]) -> list[dict]:
    """The citations, with the fact of each amount that the writer used but did not cite. Only when exactly one fact has
    that amount, so that the source is certain. Whether the sentence is true is for the sentence check."""
    cited = amounts(" ".join(facts[c["id"]] for c in citations if c["id"] in facts))
    added = []
    for amount in sorted(amounts(plain(reply)) - cited - {OLD_PRICE}):
        having = [id for id, text in facts.items() if amount in amounts(text)]
        if len(having) == 1:
            added.append({"id": having[0], "quote": facts[having[0]]})
    return citations + added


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


def resume_fits(reply: str, message: str, paused: list[str] | None) -> list[str]:
    """Only a paused campaign has something to resume. paused is what the account shows, None when nobody looked."""
    running = not paused if paused is not None else bool(RUNNING.search(message)) and "paus" not in message.lower()
    return ["the reply says to press Resume, but no campaign is paused"] if running and RESUME.search(reply) else []


def check(
    draft: dict, message: str, sources: dict[str, str], facts: dict[str, str], today: date, paused: list[str] | None = None
) -> dict[str, list[str]]:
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
    if RECONNECT.search(reply):
        promises += [found[0] for found in PROMISES_SENDING.finditer(reply)]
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
    if not any(source.startswith("finding.") for source in sources):
        why = "nobody did" if paused is None else "that look found no cause"
        promised += [f"“{found[0]}” says that someone looked at the account, and {why}" for found in LOOKED.finditer(reply)]
    return dict(zip(NAMES, (missing, inexact, promised, money, uncited, resume_fits(reply, plain(message), paused))))

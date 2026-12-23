from collections import defaultdict

LIMIT = 8
PER_LIST = 30  # how deep each list goes before merging

# plainto_tsquery wants every word to match; a customer's question needs any of them, so AND becomes OR.
# No index: the cards are few enough to read them all.
KEYWORD = """
SELECT id
FROM cards,
     (SELECT replace(plainto_tsquery('english', %s)::text, ' & ', ' | ')::tsquery AS words) AS query
WHERE to_tsvector('english', text) @@ words
ORDER BY ts_rank_cd(to_tsvector('english', text), words, 1) DESC, id
LIMIT %s
"""
MEANING = "SELECT id FROM cards ORDER BY embedding <=> %s, id LIMIT %s"
CARDS = "SELECT id, kind, source, date, text FROM cards WHERE id = ANY(%s)"


def merge(rankings: list[list[str]]) -> list[str]:
    """Reciprocal rank fusion: a card earns 1 / (60 + rank) from every list it appears in."""
    scores = defaultdict(float)
    for ranking in rankings:
        for rank, card_id in enumerate(ranking, start=1):
            scores[card_id] += 1 / (60 + rank)
    return sorted(scores, key=lambda card_id: (-scores[card_id], card_id))


def search(conn, model, queries: list[str]) -> list[dict]:
    rankings = []
    for query, vector in zip(queries, model.query_embed(queries), strict=True):
        for sql, value in ((KEYWORD, query), (MEANING, vector)):
            rankings.append([row[0] for row in conn.execute(sql, (value, PER_LIST))])
    top = merge(rankings)[:LIMIT]
    found = {row[0]: row for row in conn.execute(CARDS, (top,))}
    return [
        {"id": i, "kind": kind, "source": source, "date": date and date.isoformat(), "text": text}
        for i, kind, source, date, text in (found[card_id] for card_id in top)
    ]

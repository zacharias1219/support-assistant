LIMIT = 8
PER_LIST = 30  # how deep each list goes before merging

# Everything in one trip to the store, because the store can be far away. Each query makes two lists, by words and by
# meaning. A card earns 1 / (60 + place) from every list it is in, and the best cards win (reciprocal rank fusion).
# plainto_tsquery wants every word to match; a customer's question needs any of them, so AND becomes OR.
# No index: the cards are few enough to read them all.
SEARCH = """
WITH asked AS (
    SELECT n, replace(plainto_tsquery('english', query)::text, ' & ', ' | ')::tsquery AS words, meaning
    FROM unnest(%(queries)s::text[], %(vectors)s::vector[]) WITH ORDINALITY AS asked(query, meaning, n)
), listed AS (
    SELECT id, row_number() OVER (
        PARTITION BY n ORDER BY ts_rank_cd(to_tsvector('english', text), words, 1) DESC, id COLLATE "C") AS place
    FROM cards, asked WHERE to_tsvector('english', text) @@ words
    UNION ALL
    SELECT id, row_number() OVER (PARTITION BY n ORDER BY embedding <=> meaning, id COLLATE "C") FROM cards, asked
), best AS (
    SELECT id, sum(1.0 / (60 + place)) AS score FROM listed WHERE place <= %(per_list)s
    GROUP BY id ORDER BY score DESC, id COLLATE "C" LIMIT %(limit)s
)
SELECT id, kind, source, date, text FROM cards JOIN best USING (id) ORDER BY score DESC, id COLLATE "C"
"""


def search(conn, model, queries: list[str]) -> list[dict]:
    vectors = list(model.query_embed(queries))
    asked = {"queries": queries, "vectors": vectors, "per_list": PER_LIST, "limit": LIMIT}
    return [
        {"id": id, "kind": kind, "source": source, "date": date and date.isoformat(), "text": text}
        for id, kind, source, date, text in conn.execute(SEARCH, asked)
    ]

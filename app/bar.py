"""Whether the assistant has earned the right to answer alone (FR-46). It looks only at drafts it would have sent alone:
kb questions, high confidence, every check passed, and dealt with by a person."""

import psycopg

from app import conversations

DRAFTS = 300
EDITED = 0.1  # fewer than this share

# A draft is judged when a person rated it or finished its conversation. An unsaid "fine" counts as neither edited nor harmful.
MEASURE = """
SELECT count(*), count(*) FILTER (WHERE rating = 'harmful'), count(*) FILTER (WHERE rating IN ('bad', 'sent something else', 'harmful'))
FROM (
    SELECT t.rating FROM turns t LEFT JOIN finished f USING (conversation)
    WHERE (t.rating IS NOT NULL OR f.at IS NOT NULL)
      AND t.result->'draft'->>'needs' = 'kb'
      AND t.result->'draft'->>'confidence' = 'high'
      AND NOT jsonb_path_exists(t.result, '$.draft.checks[*].problems[*]')
      AND coalesce((t.result->'gate'->>'allow')::boolean, true)
    ORDER BY t.created DESC LIMIT %s
) judged"""


def may_answer_alone(draft: dict, gate: dict) -> bool:
    """Whether this one draft is of the kind the bar is about."""
    sure = draft["needs"] == "kb" and draft["confidence"] == "high"
    return sure and gate["allow"] and not any(check["problems"] for check in draft["checks"])


def measure(conn: psycopg.Connection) -> dict:
    conn.execute(conversations.TABLE)
    conn.execute(conversations.FINISHED)
    judged, harmful, edited = conn.execute(MEASURE, (DRAFTS,)).fetchone()
    share = edited / judged if judged else 0
    return {
        "judged": judged,
        "needed": DRAFTS,
        "harmful": harmful,
        "edited": edited,
        "edited_share": share,
        "edited_goal": EDITED,
        "met": judged >= DRAFTS and harmful == 0 and share < EDITED,
    }

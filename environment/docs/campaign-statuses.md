# Campaign statuses and why campaigns pause

| Status | Meaning |
|---|---|
| `draft` | Not launched yet |
| `running` | Sending inside working hours |
| `paused` | Stopped, either by you or automatically. The reason is shown on the campaign |
| `ended` | Every lead finished the sequence, or you ended it |

## Automatic pause reasons

| Reason | Cause | Fix |
|---|---|---|
| `out_of_credits` | Workspace balance hit 0 | Top up or wait for renewal, then Resume |
| `sender_unavailable` | None of the campaign's senders can send (disconnected or needs re-auth) | Reconnect the sender, then Resume |
| `subscription_inactive` | Trial ended or payment failed and the grace period ran out | Pick a plan or update the card, then Resume |
| `bounce_rate_high` | More than 8% of the last 100 emails bounced | Clean the list, then Resume |
| `manual` | Someone pressed Pause | Resume |

Campaigns never resume by themselves after an automatic pause. Press **Resume**.

A campaign can be `running` and still send nothing: check working hours, the daily limit, and the senders.
See [Troubleshooting: campaign not sending](troubleshooting-campaign-not-sending.md).

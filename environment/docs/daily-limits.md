# Daily limits

## Campaign daily limit

Each campaign has a **daily limit per sender**. A campaign with a limit of 50 and two senders can send up to 100 a day.
New campaigns start at 50. A limit of **0** means the campaign sends nothing, even while its status is `running`.

## Hard caps per sender

| Sender | Cap |
|---|---|
| Mailbox | 200 emails per day |
| LinkedIn | 25 connection invites per day |

LinkedIn also limits invites to about **100 per week** per profile. When LinkedIn starts refusing invites, Larkline
marks the sender `rate_limited` and stops LinkedIn invite steps for it until the week resets. Email steps keep going.
To send more LinkedIn invites, connect more LinkedIn senders.

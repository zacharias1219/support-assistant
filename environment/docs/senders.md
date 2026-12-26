# Senders: connecting mailboxes and LinkedIn

A **sender** is an account Larkline sends from: a mailbox or a LinkedIn profile. A campaign can use several senders
and spreads its sends across them.

## Connect a mailbox

- **Google Workspace / Gmail** and **Microsoft 365 / Outlook**: Senders > Add sender > choose the provider and sign
  in. This uses OAuth; you never give us your password.
- **Any other provider**: Senders > Add sender > SMTP/IMAP. Enter the SMTP and IMAP host, port, username and password.
  - If your mailbox has 2-step verification (most Gmail and Outlook accounts do), you must create an **app password**
    at your provider and use it here. Your normal password will fail with `535 authentication failed`.
  - IMAP must be on, or replies will not reach your Inbox.

## Connect LinkedIn

Senders > Add sender > LinkedIn. Log in inside the secure window. If LinkedIn asks for a code, enter it there.
If the window closes straight away, allow pop-ups for app.larkline.example. One LinkedIn profile per sender.

## Sender status

| Status | Meaning | What to do |
|---|---|---|
| `connected` | Working | Nothing |
| `disconnected` | We lost access: password changed, access revoked, OAuth token expired | Senders > Reconnect |
| `needs_reauth` | LinkedIn session expired (about every 30 days, or after you log in on a new device) | Senders > Reconnect |
| `rate_limited` | The provider is throttling (for LinkedIn usually the weekly invite cap) | Wait; it clears on its own |

Changing your mailbox password, or an admin revoking third-party access, disconnects the sender.
Campaigns that have no usable sender pause with reason `sender_unavailable`. After you reconnect, press **Resume**.

Plan limits: Starter 2 senders, Growth 10, Agency 50.

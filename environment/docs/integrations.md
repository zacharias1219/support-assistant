# Integrations

## CRM webhook (all plans)

Settings > Integrations > Webhook. Add an HTTPS URL. Larkline sends a JSON `POST` on these events:

- `reply_received`
- `lead_interested`
- `campaign_ended`

Payload: `event`, `workspace_id`, `campaign_id`, `lead` (`email`, `linkedin_url`, `first_name`, custom fields), `ts`.
Your endpoint must answer 2xx within 10 seconds. Failed deliveries are retried **3 times** with backoff, then dropped.

## HubSpot (Growth and Agency)

Native two-way contact sync. Settings > Integrations > HubSpot.

## Salesforce

There is no native Salesforce integration. Use the webhook or Zapier.

## Zapier (all plans)

Triggers for the same events as the webhook.

## Public API (Growth and Agency)

API keys in Settings > API. Docs at app.larkline.example/api.

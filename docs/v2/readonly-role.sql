-- The assistant's login for the account data: it can read these eight tables and nothing else.
-- Run it yourself in the account project, after replacing CHANGE_ME. Never commit or share the password.
CREATE ROLE assistant_ro LOGIN PASSWORD 'CHANGE_ME' NOSUPERUSER NOCREATEDB NOCREATEROLE;
GRANT USAGE ON SCHEMA public TO assistant_ro;
GRANT SELECT ON users, workspaces, memberships, subscriptions, campaigns, senders, events, logs TO assistant_ro;
ALTER ROLE assistant_ro SET default_transaction_read_only = on;
ALTER ROLE assistant_ro SET statement_timeout = '5s';

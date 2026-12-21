-- Persistent Fernet-encrypted OAuth 2.1 DCR clients, auth codes, access tokens, and refresh tokens.
-- Survives Render free-tier container sleep/restarts and keeps MCP tokens bound to Auth0 user `sub`.
CREATE TABLE IF NOT EXISTS public.oauth_kv (
    kind TEXT NOT NULL,
    item_key TEXT NOT NULL,
    encrypted_payload TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (kind, item_key)
);

ALTER TABLE public.oauth_kv ENABLE ROW LEVEL SECURITY;

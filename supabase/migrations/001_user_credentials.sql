-- Supabase / PostgreSQL declarative migration for Cryptid-Running Garmin Worm
-- Follows Supabase Postgres best practices: TIMESTAMPTZ, RLS enabled, indexed timestamps.

CREATE TABLE IF NOT EXISTS public.user_credentials (
    user_id TEXT PRIMARY KEY,
    encrypted_payload TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_user_credentials_updated_at
    ON public.user_credentials (updated_at DESC);

-- Enable Row-Level Security (RLS) so client-side anon keys cannot read encrypted credentials.
-- Backend service_role / direct Postgres connections bypass RLS safely.
ALTER TABLE public.user_credentials ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Users can manage own credentials" ON public.user_credentials;
CREATE POLICY "Users can manage own credentials"
    ON public.user_credentials
    FOR ALL
    USING ((SELECT auth.uid())::text = user_id)
    WITH CHECK ((SELECT auth.uid())::text = user_id);

-- Anonymized user question topic signals (zero PII, zero raw prompts, zero health data).
-- Used to score recurring feature asks and generate weekly prioritized checklists.
CREATE TABLE IF NOT EXISTS public.feature_signals (
    id BIGSERIAL PRIMARY KEY,
    topic TEXT NOT NULL,
    category TEXT NOT NULL,
    skill_id TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_feature_signals_created_at
    ON public.feature_signals (created_at DESC);

ALTER TABLE public.feature_signals ENABLE ROW LEVEL SECURITY;

ALTER TABLE analysis_jobs
    ADD COLUMN IF NOT EXISTS claim_token_hash TEXT,
    ADD COLUMN IF NOT EXISTS lease_expires_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT now();

CREATE INDEX IF NOT EXISTS analysis_jobs_claimable
    ON analysis_jobs (next_attempt_at, id)
    WHERE status IN ('pending', 'retry_wait', 'processing');

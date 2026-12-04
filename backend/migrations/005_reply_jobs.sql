CREATE TABLE IF NOT EXISTS reply_jobs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversation_id BIGINT NOT NULL REFERENCES conversations(id),
    inbound_message_id BIGINT NOT NULL UNIQUE REFERENCES messages(id),
    conversation_revision INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'retry_wait', 'sent', 'superseded', 'failed', 'uncertain')),
    attempts INTEGER NOT NULL DEFAULT 0,
    lease_expires_at TIMESTAMPTZ,
    next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    send_started_at TIMESTAMPTZ,
    provider_message_id TEXT,
    last_error_code TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS reply_jobs_claim_order
    ON reply_jobs (next_attempt_at, id)
    WHERE status IN ('pending', 'retry_wait', 'processing');

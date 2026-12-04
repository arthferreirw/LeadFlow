CREATE TABLE IF NOT EXISTS analysis_jobs (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conversation_id BIGINT NOT NULL REFERENCES conversations(id),
    conversation_revision INTEGER NOT NULL CHECK (conversation_revision > 0),
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'retry_wait', 'completed', 'failed', 'superseded')),
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (conversation_id, conversation_revision)
);

CREATE INDEX IF NOT EXISTS analysis_jobs_pending
    ON analysis_jobs (created_at, id) WHERE status = 'pending';

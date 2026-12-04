CREATE TABLE IF NOT EXISTS handoffs (
    conversation_id BIGINT PRIMARY KEY REFERENCES conversations(id),
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
    reason TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS handoffs_open_queue
    ON handoffs (updated_at, conversation_id) WHERE status = 'open';

CREATE TABLE IF NOT EXISTS lead_analyses (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    job_id BIGINT NOT NULL UNIQUE REFERENCES analysis_jobs(id),
    conversation_id BIGINT NOT NULL REFERENCES conversations(id),
    conversation_revision INTEGER NOT NULL,
    intent TEXT NOT NULL CHECK (intent IN ('pedido_de_preco', 'interesse_no_produto', 'agendamento', 'duvida', 'suporte', 'sem_interesse', 'indefinida')),
    temperature TEXT NOT NULL CHECK (temperature IN ('frio', 'morno', 'quente', 'indefinido')),
    rationale TEXT NOT NULL,
    summary TEXT NOT NULL,
    next_step TEXT NOT NULL,
    evidence_message_ids BIGINT[] NOT NULL DEFAULT '{}',
    model_name TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (conversation_id, conversation_revision)
);

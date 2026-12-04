ALTER TABLE conversations
ADD COLUMN IF NOT EXISTS stage_updated_by TEXT NOT NULL DEFAULT 'system'
CHECK (stage_updated_by IN ('system', 'ai', 'human'));

ALTER TABLE conversations
ADD COLUMN IF NOT EXISTS stage_updated_at TIMESTAMPTZ NOT NULL DEFAULT now();

CREATE TABLE IF NOT EXISTS conversation_profiles (
    conversation_id BIGINT PRIMARY KEY REFERENCES conversations(id) ON DELETE CASCADE,
    customer_name TEXT,
    pet_name TEXT,
    pet_species TEXT,
    pet_size TEXT,
    service_name TEXT,
    service_price TEXT,
    preferred_schedule TEXT,
    notes TEXT,
    ai_summary TEXT,
    stage_reason TEXT,
    updated_by TEXT NOT NULL DEFAULT 'ai' CHECK (updated_by IN ('ai', 'human')),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

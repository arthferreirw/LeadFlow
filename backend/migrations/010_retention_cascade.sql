CREATE INDEX IF NOT EXISTS conversations_lead_id_idx ON conversations (lead_id);
CREATE INDEX IF NOT EXISTS reply_jobs_conversation_id_idx ON reply_jobs (conversation_id);

ALTER TABLE conversations
    DROP CONSTRAINT conversations_lead_id_fkey,
    ADD CONSTRAINT conversations_lead_id_fkey
        FOREIGN KEY (lead_id) REFERENCES leads(id) ON DELETE CASCADE;

ALTER TABLE messages
    DROP CONSTRAINT messages_conversation_id_fkey,
    ADD CONSTRAINT messages_conversation_id_fkey
        FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE;

ALTER TABLE analysis_jobs
    DROP CONSTRAINT analysis_jobs_conversation_id_fkey,
    ADD CONSTRAINT analysis_jobs_conversation_id_fkey
        FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE;

ALTER TABLE lead_analyses
    DROP CONSTRAINT lead_analyses_job_id_fkey,
    ADD CONSTRAINT lead_analyses_job_id_fkey
        FOREIGN KEY (job_id) REFERENCES analysis_jobs(id) ON DELETE CASCADE,
    DROP CONSTRAINT lead_analyses_conversation_id_fkey,
    ADD CONSTRAINT lead_analyses_conversation_id_fkey
        FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE;

ALTER TABLE reply_jobs
    DROP CONSTRAINT reply_jobs_conversation_id_fkey,
    ADD CONSTRAINT reply_jobs_conversation_id_fkey
        FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    DROP CONSTRAINT reply_jobs_inbound_message_id_fkey,
    ADD CONSTRAINT reply_jobs_inbound_message_id_fkey
        FOREIGN KEY (inbound_message_id) REFERENCES messages(id) ON DELETE CASCADE;

ALTER TABLE handoffs
    DROP CONSTRAINT handoffs_conversation_id_fkey,
    ADD CONSTRAINT handoffs_conversation_id_fkey
        FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE;

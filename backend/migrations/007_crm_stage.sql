ALTER TABLE conversations
ADD COLUMN IF NOT EXISTS stage TEXT NOT NULL DEFAULT 'novo'
CHECK (stage IN ('novo', 'em_atendimento', 'acompanhamento', 'concluido'));

UPDATE conversations c
SET stage = 'acompanhamento'
WHERE c.stage = 'novo'
  AND EXISTS (
      SELECT 1 FROM handoffs h
      WHERE h.conversation_id = c.id AND h.status = 'open'
  );

UPDATE conversations c
SET stage = 'em_atendimento'
WHERE c.stage = 'novo'
  AND EXISTS (
      SELECT 1 FROM messages m
      WHERE m.conversation_id = c.id AND m.direction = 'outbound'
  );

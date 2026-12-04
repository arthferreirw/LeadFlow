ALTER TABLE analysis_jobs
ADD COLUMN IF NOT EXISTS last_error_code TEXT;

ALTER TABLE lead_analyses
ADD COLUMN IF NOT EXISTS review_status TEXT NOT NULL DEFAULT 'pending'
CHECK (review_status IN ('pending', 'approved', 'rejected'));

ALTER TABLE lead_analyses
ADD COLUMN IF NOT EXISTS reviewed_at TIMESTAMPTZ;

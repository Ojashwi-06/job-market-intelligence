BEGIN;

-- Time-based job analysis
CREATE INDEX IF NOT EXISTS idx_jobs_published_at
ON jobs (published_at DESC);


-- Company-based filtering and joins
CREATE INDEX IF NOT EXISTS idx_jobs_company_id
ON jobs (company_id);


-- Employment type analysis
CREATE INDEX IF NOT EXISTS idx_jobs_employment_type
ON jobs (employment_type);


-- Salary analysis within the same currency
CREATE INDEX IF NOT EXISTS idx_jobs_currency_salary
ON jobs (currency, annual_avg_salary)
WHERE annual_avg_salary IS NOT NULL;


-- India-eligible job opportunities
CREATE INDEX IF NOT EXISTS idx_jobs_india_published
ON jobs (published_at DESC)
WHERE india_eligible = TRUE;


-- Reverse lookup of jobs by skill
CREATE INDEX IF NOT EXISTS idx_job_skills_skill_id
ON job_skills (skill_id);


-- Retrieve jobs belonging to a batch
CREATE INDEX IF NOT EXISTS idx_job_batches_batch_id
ON job_batches (batch_id);


-- Search within job category arrays
CREATE INDEX IF NOT EXISTS idx_jobs_categories
ON jobs USING GIN (categories);


COMMIT;

ANALYZE;
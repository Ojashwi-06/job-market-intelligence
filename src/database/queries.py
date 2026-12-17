INSERT_BATCH = """
INSERT INTO ingestion_batches (
    batch_id,
    ingested_at,
    raw_count,
    accepted_count,
    rejected_count,
    duplicates_removed,
    processed_count,
    quality_status
)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
"""


INSERT_COMPANY = """
INSERT INTO companies (
    company_slug,
    company_name
)
VALUES (%s, %s);
"""


INSERT_SKILL = """
INSERT INTO skills (
    skill_name
)
VALUES (%s);
"""


SELECT_COMPANIES = """
SELECT company_slug, company_id
FROM companies;
"""


SELECT_SKILLS = """
SELECT skill_name, skill_id
FROM skills;
"""


INSERT_JOB = """
INSERT INTO jobs (
    job_id,
    guid,
    company_id,
    title,
    description,
    employment_type,
    seniority,
    min_salary,
    max_salary,
    salary_period,
    currency,
    annual_min_salary,
    annual_max_salary,
    annual_avg_salary,
    salary_disclosed,
    location_restrictions,
    timezone_restrictions,
    categories,
    parent_categories,
    skill_categories,
    published_at,
    expires_at,
    application_link,
    is_worldwide,
    india_eligible,
    first_seen_at,
    last_seen_at
)
VALUES (
    %(job_id)s,
    %(guid)s,
    %(company_id)s,
    %(title)s,
    %(description)s,
    %(employment_type)s,
    %(seniority)s,
    %(min_salary)s,
    %(max_salary)s,
    %(salary_period)s,
    %(currency)s,
    %(annual_min_salary)s,
    %(annual_max_salary)s,
    %(annual_avg_salary)s,
    %(salary_disclosed)s,
    %(location_restrictions)s,
    %(timezone_restrictions)s,
    %(categories)s,
    %(parent_categories)s,
    %(skill_categories)s,
    %(published_at)s,
    %(expires_at)s,
    %(application_link)s,
    %(is_worldwide)s,
    %(india_eligible)s,
    %(first_seen_at)s,
    %(last_seen_at)s
);
"""


INSERT_JOB_SKILL = """
INSERT INTO job_skills (
    job_id,
    skill_id
)
VALUES (%s, %s);
"""


INSERT_JOB_BATCH = """
INSERT INTO job_batches (
    job_id,
    batch_id
)
VALUES (%s, %s);
"""

UPSERT_COMPANY = """
INSERT INTO companies (
    company_slug,
    company_name
)
VALUES (%s, %s)
ON CONFLICT (company_slug)
DO UPDATE SET
    company_name = EXCLUDED.company_name,
    updated_at = NOW();
"""

UPSERT_SKILL = """
INSERT INTO skills (skill_name)
VALUES (%s)
ON CONFLICT (skill_name)
DO NOTHING;
"""

CHECK_BATCH_EXISTS = """
SELECT EXISTS (
    SELECT 1
    FROM ingestion_batches
    WHERE batch_id = %s
);
"""

SELECT_LATEST_BATCH_TIME = """
SELECT MAX(ingested_at)
FROM ingestion_batches;
"""

UPSERT_JOB = INSERT_JOB.strip().rstrip(";") + """
ON CONFLICT (job_id)
DO UPDATE SET
    company_id = EXCLUDED.company_id,
    title = EXCLUDED.title,
    description = EXCLUDED.description,
    employment_type = EXCLUDED.employment_type,
    seniority = EXCLUDED.seniority,
    min_salary = EXCLUDED.min_salary,
    max_salary = EXCLUDED.max_salary,
    salary_period = EXCLUDED.salary_period,
    currency = EXCLUDED.currency,
    annual_min_salary = EXCLUDED.annual_min_salary,
    annual_max_salary = EXCLUDED.annual_max_salary,
    annual_avg_salary = EXCLUDED.annual_avg_salary,
    salary_disclosed = EXCLUDED.salary_disclosed,
    location_restrictions = EXCLUDED.location_restrictions,
    timezone_restrictions = EXCLUDED.timezone_restrictions,
    categories = EXCLUDED.categories,
    parent_categories = EXCLUDED.parent_categories,
    skill_categories = EXCLUDED.skill_categories,
    published_at = EXCLUDED.published_at,
    expires_at = EXCLUDED.expires_at,
    application_link = EXCLUDED.application_link,
    is_worldwide = EXCLUDED.is_worldwide,
    india_eligible = EXCLUDED.india_eligible,
    last_seen_at = EXCLUDED.last_seen_at
WHERE EXCLUDED.last_seen_at >= jobs.last_seen_at;
"""

DELETE_JOB_SKILLS = """
DELETE FROM job_skills
WHERE job_id = ANY(%s::char(64)[]);
"""

UPSERT_JOB_SKILL = """
INSERT INTO job_skills (
    job_id,
    skill_id
)
VALUES (%s, %s)
ON CONFLICT (job_id, skill_id)
DO NOTHING;
"""

UPSERT_JOB_BATCH = """
INSERT INTO job_batches (
    job_id,
    batch_id
)
VALUES (%s, %s)
ON CONFLICT (job_id, batch_id)
DO NOTHING;
"""
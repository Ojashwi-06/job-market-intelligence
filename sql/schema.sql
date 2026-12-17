BEGIN;

-- ==========================================
-- Job Market Intelligence
-- PostgreSQL Database Schema
-- ==========================================


-- 1. Companies

CREATE TABLE IF NOT EXISTS companies (
    company_id BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    company_slug TEXT NOT NULL UNIQUE,
    company_name TEXT NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CHECK (LENGTH(TRIM(company_slug)) > 0),
    CHECK (LENGTH(TRIM(company_name)) > 0)
);


-- 2. Skills

CREATE TABLE IF NOT EXISTS skills (
    skill_id BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    skill_name TEXT NOT NULL UNIQUE,

    CHECK (LENGTH(TRIM(skill_name)) > 0)
);


-- 3. Ingestion batches

CREATE TABLE IF NOT EXISTS ingestion_batches (
    batch_id TEXT PRIMARY KEY,

    ingested_at TIMESTAMPTZ NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    raw_count INTEGER NOT NULL,
    accepted_count INTEGER NOT NULL,
    rejected_count INTEGER NOT NULL,
    duplicates_removed INTEGER NOT NULL,
    processed_count INTEGER NOT NULL,

    quality_status TEXT NOT NULL,

    CHECK (raw_count >= 0),
    CHECK (accepted_count >= 0),
    CHECK (rejected_count >= 0),
    CHECK (duplicates_removed >= 0),
    CHECK (processed_count >= 0),

    CHECK (
        raw_count = accepted_count + rejected_count
    ),

    CHECK (
        accepted_count =
        processed_count + duplicates_removed
    ),

    CHECK (
        quality_status IN (
            'PASS',
            'PASS_WITH_WARNINGS',
            'FAIL'
        )
    )
);


-- 4. Jobs

CREATE TABLE IF NOT EXISTS jobs (
    job_id CHAR(64) PRIMARY KEY,
    guid TEXT NOT NULL UNIQUE,

    company_id BIGINT NOT NULL
        REFERENCES companies(company_id),

    title TEXT NOT NULL,
    description TEXT NOT NULL,
    employment_type TEXT,

    seniority TEXT[] NOT NULL DEFAULT '{}',

    min_salary NUMERIC,
    max_salary NUMERIC,
    salary_period TEXT,
    currency VARCHAR(3),

    annual_min_salary NUMERIC,
    annual_max_salary NUMERIC,
    annual_avg_salary NUMERIC,

    salary_disclosed BOOLEAN NOT NULL DEFAULT FALSE,

    location_restrictions TEXT[] NOT NULL DEFAULT '{}',

    timezone_restrictions DOUBLE PRECISION[]
        NOT NULL DEFAULT '{}',

    categories TEXT[] NOT NULL DEFAULT '{}',
    parent_categories TEXT[] NOT NULL DEFAULT '{}',
    skill_categories TEXT[] NOT NULL DEFAULT '{}',

    published_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ,

    application_link TEXT NOT NULL,

    is_worldwide BOOLEAN NOT NULL DEFAULT FALSE,
    india_eligible BOOLEAN NOT NULL DEFAULT FALSE,

    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CHECK (job_id ~ '^[0-9a-f]{64}$'),
    CHECK (LENGTH(TRIM(guid)) > 0),
    CHECK (LENGTH(TRIM(title)) > 0),
    CHECK (LENGTH(TRIM(description)) > 0),
    CHECK (LENGTH(TRIM(application_link)) > 0),

    CHECK (min_salary >= 0),
    CHECK (max_salary >= 0),
    CHECK (annual_min_salary >= 0),
    CHECK (annual_max_salary >= 0),
    CHECK (annual_avg_salary >= 0),

    CHECK (
        min_salary IS NULL
        OR max_salary IS NULL
        OR min_salary <= max_salary
    ),

    CHECK (
        annual_min_salary IS NULL
        OR annual_max_salary IS NULL
        OR annual_min_salary <= annual_max_salary
    ),

    CHECK (first_seen_at <= last_seen_at)
);


-- 5. Job-skill relationships

CREATE TABLE IF NOT EXISTS job_skills (
    job_id CHAR(64) NOT NULL
        REFERENCES jobs(job_id)
        ON DELETE CASCADE,

    skill_id BIGINT NOT NULL
        REFERENCES skills(skill_id)
        ON DELETE RESTRICT,

    PRIMARY KEY (job_id, skill_id)
);


-- 6. Job-batch relationships

CREATE TABLE IF NOT EXISTS job_batches (
    job_id CHAR(64) NOT NULL
        REFERENCES jobs(job_id)
        ON DELETE CASCADE,

    batch_id TEXT NOT NULL
        REFERENCES ingestion_batches(batch_id)
        ON DELETE RESTRICT,

    PRIMARY KEY (job_id, batch_id)
);

COMMIT;
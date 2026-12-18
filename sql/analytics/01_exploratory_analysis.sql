--Query 1 — Dataset overview
--Business question: How large is our current job market dataset?
SELECT
    COUNT(*) AS total_jobs,
    COUNT(DISTINCT company_id) AS total_companies,
    COUNT(DISTINCT employment_type) AS employment_types,
    COUNT(DISTINCT currency) AS currencies,
    MIN(published_at) AS earliest_job,
    MAX(published_at) AS latest_job
FROM jobs;

--Query 2 — Employment type distribution
--Business question: What types of employment opportunities are available?
SELECT
    COALESCE(employment_type, 'Unknown') AS employment_type,
    COUNT(*) AS job_count,
    ROUND(
        100.0 * COUNT(*) /
        (SELECT COUNT(*) FROM jobs),
        2
    ) AS percentage
FROM jobs
GROUP BY COALESCE(employment_type, 'Unknown')
ORDER BY job_count DESC;

--Query 3 — Geographic eligibility analysis
--Business question: How many remote jobs are potentially accessible to candidates in India?
SELECT
    COUNT(*) AS total_jobs,

    COUNT(*) FILTER (
        WHERE is_worldwide = TRUE
    ) AS worldwide_jobs,

    COUNT(*) FILTER (
        WHERE india_eligible = TRUE
    ) AS india_eligible_jobs,

    COUNT(*) FILTER (
        WHERE india_eligible = FALSE
    ) AS other_jobs,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE india_eligible = TRUE
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS india_eligible_percentage

FROM jobs;

--Query 4 — Salary disclosure analysis
--Business question: How transparent are companies about compensation?
SELECT
    COUNT(*) AS total_jobs,

    COUNT(*) FILTER (
        WHERE salary_disclosed = TRUE
    ) AS salary_disclosed_jobs,

    COUNT(*) FILTER (
        WHERE salary_disclosed = FALSE
    ) AS salary_undisclosed_jobs,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE salary_disclosed = TRUE
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS disclosure_percentage

FROM jobs;

--Query 5 — Currency distribution
SELECT
    COALESCE(currency, 'Unknown') AS currency,
    COUNT(*) AS total_jobs,

    COUNT(*) FILTER (
        WHERE salary_disclosed = TRUE
    ) AS salary_disclosed_jobs

FROM jobs
GROUP BY COALESCE(currency, 'Unknown')
ORDER BY total_jobs DESC;

--Query 6 — Daily job publication trends
--Business question: On which dates were the most job listings published?
SELECT
    (published_at AT TIME ZONE 'UTC')::DATE
        AS publication_date,
    COUNT(*) AS jobs_published

FROM jobs

GROUP BY
    (published_at AT TIME ZONE 'UTC')::DATE

ORDER BY publication_date;

--Query 7 — Skill extraction coverage
--Business question: How many job listings contain recognizable technical skills?
SELECT
    COUNT(*) AS total_jobs,

    COUNT(*) FILTER (
        WHERE EXISTS (
            SELECT 1
            FROM job_skills js
            WHERE js.job_id = j.job_id
        )
    ) AS jobs_with_skills,

    COUNT(*) FILTER (
        WHERE NOT EXISTS (
            SELECT 1
            FROM job_skills js
            WHERE js.job_id = j.job_id
        )
    ) AS jobs_without_skills,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE EXISTS (
                SELECT 1
                FROM job_skills js
                WHERE js.job_id = j.job_id
            )
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS skill_coverage_percentage

FROM jobs j;

--Query 8 — Pipeline ingestion statistics
SELECT
    COUNT(*) AS total_batches,
    SUM(raw_count) AS raw_records,
    SUM(accepted_count) AS accepted_records,
    SUM(rejected_count) AS rejected_records,
    SUM(duplicates_removed) AS duplicates_removed,
    SUM(processed_count) AS processed_records,

    ROUND(
        100.0 * SUM(accepted_count) /
        NULLIF(SUM(raw_count), 0),
        2
    ) AS acceptance_rate,

    ROUND(
        100.0 * SUM(duplicates_removed) /
        NULLIF(SUM(raw_count), 0),
        2
    ) AS duplicate_rate

FROM ingestion_batches;
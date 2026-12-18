--view 1 job market overview
CREATE SCHEMA IF NOT EXISTS analytics;

CREATE OR REPLACE VIEW analytics.vw_market_overview AS

SELECT
    COUNT(*) AS total_jobs,

    COUNT(DISTINCT company_id) AS total_companies,

    COUNT(*) FILTER (
        WHERE india_eligible
    ) AS india_eligible_jobs,

    COUNT(*) FILTER (
        WHERE is_worldwide
    ) AS worldwide_jobs,

    COUNT(*) FILTER (
        WHERE salary_disclosed
    ) AS salary_disclosed_jobs,

    COUNT(*) FILTER (
        WHERE CARDINALITY(skill_categories) > 0
    ) AS jobs_with_skill_categories,

    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE salary_disclosed
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS salary_disclosure_pct,

    MIN(published_at) AS earliest_publication,

    MAX(published_at) AS latest_publication

FROM public.jobs;

SELECT * FROM analytics.vw_market_overview;

--view 2 skill demand intelligence
CREATE OR REPLACE VIEW analytics.vw_skill_demand AS

WITH skill_counts AS (
    SELECT
        s.skill_id,
        s.skill_name,

        COUNT(js.job_id) AS total_jobs,

        COUNT(js.job_id) FILTER (
            WHERE j.india_eligible
        ) AS india_jobs

    FROM public.skills s

    JOIN public.job_skills js
        ON s.skill_id = js.skill_id

    JOIN public.jobs j
        ON js.job_id = j.job_id

    GROUP BY s.skill_id, s.skill_name
)

SELECT
    skill_id,
    skill_name,
    total_jobs,
    india_jobs,

    ROUND(
        100.0 * total_jobs /
        NULLIF((
            SELECT COUNT(*) FROM public.jobs
        ), 0),
        2
    ) AS market_percentage,

    ROUND(
        100.0 * india_jobs /
        NULLIF((
            SELECT COUNT(*)
            FROM public.jobs
            WHERE india_eligible
        ), 0),
        2
    ) AS india_percentage,

    DENSE_RANK() OVER (
        ORDER BY total_jobs DESC
    ) AS demand_rank

FROM skill_counts;

SELECT *
FROM analytics.vw_skill_demand
ORDER BY demand_rank, skill_name
LIMIT 10;

--view 3 salary intelligence
CREATE OR REPLACE VIEW analytics.vw_salary_statistics AS

SELECT
    currency,

    COUNT(*) AS sample_size,

    ROUND(
        MIN(annual_avg_salary), 2
    ) AS minimum_salary,

    ROUND(
        AVG(annual_avg_salary), 2
    ) AS mean_salary,

    ROUND((
        PERCENTILE_CONT(0.25)
        WITHIN GROUP (
            ORDER BY annual_avg_salary
        )
    )::NUMERIC, 2) AS p25_salary,

    ROUND((
        PERCENTILE_CONT(0.50)
        WITHIN GROUP (
            ORDER BY annual_avg_salary
        )
    )::NUMERIC, 2) AS median_salary,

    ROUND((
        PERCENTILE_CONT(0.75)
        WITHIN GROUP (
            ORDER BY annual_avg_salary
        )
    )::NUMERIC, 2) AS p75_salary,

    ROUND(
        MAX(annual_avg_salary), 2
    ) AS maximum_salary

FROM public.jobs

WHERE annual_avg_salary IS NOT NULL
AND currency IS NOT NULL

GROUP BY currency;

SELECT *
FROM analytics.vw_salary_statistics
ORDER BY sample_size DESC;

--view 4 company intelligence
CREATE OR REPLACE VIEW analytics.vw_company_intelligence AS

WITH job_stats AS (

    SELECT
        company_id,
        COUNT(*) AS total_jobs,

        COUNT(*) FILTER (
            WHERE india_eligible
        ) AS india_jobs,

        COUNT(*) FILTER (
            WHERE salary_disclosed
        ) AS salary_jobs

    FROM public.jobs
    GROUP BY company_id
),

skill_stats AS (

    SELECT
        j.company_id,
        COUNT(DISTINCT js.skill_id)
            AS distinct_skills

    FROM public.jobs j

    JOIN public.job_skills js
        ON j.job_id = js.job_id

    GROUP BY j.company_id
)

SELECT
    c.company_id,
    c.company_name,
    j.total_jobs,
    j.india_jobs,

    COALESCE(s.distinct_skills, 0)
        AS distinct_skills,

    ROUND(
        100.0 * j.salary_jobs /
        NULLIF(j.total_jobs, 0),
        2
    ) AS salary_disclosure_pct

FROM public.companies c

JOIN job_stats j
    ON c.company_id = j.company_id

LEFT JOIN skill_stats s
    ON c.company_id = s.company_id;

SELECT *
FROM analytics.vw_company_intelligence
ORDER BY total_jobs DESC, company_name
LIMIT 10;

--view 5 daily production trends
CREATE OR REPLACE VIEW analytics.vw_daily_trends AS

WITH daily_counts AS (

    SELECT
        (published_at AT TIME ZONE 'UTC')::DATE
            AS publication_date,

        COUNT(*) AS jobs_published,

        COUNT(*) FILTER (
            WHERE india_eligible
        ) AS india_jobs

    FROM public.jobs
    GROUP BY 1
),

date_spine AS (

    SELECT GENERATE_SERIES(
        MIN(publication_date)::TIMESTAMP,
        MAX(publication_date)::TIMESTAMP,
        INTERVAL '1 day'
    )::DATE AS publication_date

    FROM daily_counts
),

daily_jobs AS (

    SELECT
        d.publication_date,

        COALESCE(c.jobs_published, 0)
            AS jobs_published,

        COALESCE(c.india_jobs, 0)
            AS india_jobs

    FROM date_spine d

    LEFT JOIN daily_counts c
        ON d.publication_date = c.publication_date
)

SELECT
    publication_date,
    jobs_published,
    india_jobs,

    ROUND(
        AVG(jobs_published) OVER (
            ORDER BY publication_date
            ROWS BETWEEN 6 PRECEDING
            AND CURRENT ROW
        ), 2
    ) AS rolling_7day_average,

    SUM(jobs_published) OVER (
        ORDER BY publication_date
        ROWS BETWEEN UNBOUNDED PRECEDING
        AND CURRENT ROW
    ) AS cumulative_jobs

FROM daily_jobs;

SELECT *
FROM analytics.vw_daily_trends
ORDER BY publication_date;

--view 6 pipeline monitoring
CREATE OR REPLACE VIEW analytics.vw_pipeline_monitoring AS

SELECT
    batch_id,
    ingested_at,
    loaded_at,
    raw_count,
    accepted_count,
    rejected_count,
    duplicates_removed,
    processed_count,
    quality_status,

    ROUND(
        100.0 * accepted_count /
        NULLIF(raw_count, 0),
        2
    ) AS acceptance_rate,

    ROUND(
        100.0 * duplicates_removed /
        NULLIF(raw_count, 0),
        2
    ) AS duplicate_rate,

    SUM(processed_count) OVER (
        ORDER BY ingested_at, batch_id
        ROWS BETWEEN UNBOUNDED PRECEDING
        AND CURRENT ROW
    ) AS cumulative_processed

FROM public.ingestion_batches;

SELECT *
FROM analytics.vw_pipeline_monitoring
ORDER BY ingested_at;

--view 7 enriched job explorer
CREATE OR REPLACE VIEW analytics.vw_job_explorer AS

SELECT
    j.job_id,
    j.title,
    c.company_name,
    j.employment_type,
    j.seniority,
    j.currency,
    j.annual_min_salary,
    j.annual_max_salary,
    j.annual_avg_salary,
    j.salary_disclosed,
    j.india_eligible,
    j.is_worldwide,
    j.location_restrictions,
    j.published_at,
    j.expires_at,
    j.application_link,

    COUNT(s.skill_id) AS skill_count,

    COALESCE(
        ARRAY_AGG(
            s.skill_name
            ORDER BY s.skill_name
        ) FILTER (
            WHERE s.skill_id IS NOT NULL
        ),
        ARRAY[]::TEXT[]
    ) AS skills

FROM public.jobs j

JOIN public.companies c
    ON j.company_id = c.company_id

LEFT JOIN public.job_skills js
    ON j.job_id = js.job_id

LEFT JOIN public.skills s
    ON js.skill_id = s.skill_id

GROUP BY j.job_id, c.company_name;

SELECT
    title,
    company_name,
    skill_count,
    skills
FROM analytics.vw_job_explorer
ORDER BY skill_count DESC
LIMIT 10;
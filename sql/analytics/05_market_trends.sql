--Query 1 — Comparing ranking functions
WITH skill_demand AS (
    SELECT
        s.skill_name,
        COUNT(js.job_id) AS job_count
    FROM skills s
    JOIN job_skills js
        ON s.skill_id = js.skill_id
    GROUP BY s.skill_id, s.skill_name
)
SELECT
    skill_name,
    job_count,
    ROW_NUMBER() OVER (
        ORDER BY job_count DESC, skill_name
    ) AS row_number,

    RANK() OVER (
        ORDER BY job_count DESC
    ) AS skill_rank,

    DENSE_RANK() OVER (
        ORDER BY job_count DESC
    ) AS dense_rank
FROM skill_demand
ORDER BY row_number;

--Query 2 — Top three highest-paying jobs per currency
WITH ranked_jobs AS (
    SELECT
        j.title,
        c.company_name,
        j.currency,
        j.annual_avg_salary,

        ROW_NUMBER() OVER (
            PARTITION BY j.currency
            ORDER BY
                j.annual_avg_salary DESC,
                j.job_id
        ) AS salary_rank

    FROM jobs j

    JOIN companies c
        ON j.company_id = c.company_id

    WHERE j.annual_avg_salary IS NOT NULL
    AND j.currency IS NOT NULL
)
SELECT *
FROM ranked_jobs
WHERE salary_rank <= 3
ORDER BY currency, salary_rank;

--Query 3 — Compare individual salaries with their currency average
WITH salary_comparison AS (
    SELECT
        j.title,
        c.company_name,
        j.currency,
        j.annual_avg_salary,

        AVG(j.annual_avg_salary) OVER (
            PARTITION BY j.currency
        ) AS currency_average
    FROM jobs j
    JOIN companies c
        ON j.company_id = c.company_id
    WHERE j.annual_avg_salary IS NOT NULL
    AND j.currency IS NOT NULL
)

SELECT
    title,
    company_name,
    currency,
    annual_avg_salary,

    ROUND(currency_average, 2)
        AS currency_average,

    ROUND(
        annual_avg_salary - currency_average,
        2
    ) AS salary_difference,

    ROUND(
        100.0 *
        (annual_avg_salary - currency_average)
        / NULLIF(currency_average, 0),
        2
    ) AS difference_percentage

FROM salary_comparison
ORDER BY currency, salary_difference DESC;

--Query 4 — Daily publication trends using LAG and LEAD
WITH daily_counts AS (
    SELECT
        (published_at AT TIME ZONE 'UTC')::DATE
            AS publication_date,
        COUNT(*) AS jobs_published
    FROM jobs
    GROUP BY 1
),

date_spine AS (
    SELECT generate_series(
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
            AS jobs_published
    FROM date_spine d
    LEFT JOIN daily_counts c
        ON d.publication_date = c.publication_date
),

daily_comparison AS (
    SELECT
        publication_date,
        jobs_published,

        LAG(jobs_published) OVER (
            ORDER BY publication_date
        ) AS previous_day_jobs,

        LEAD(jobs_published) OVER (
            ORDER BY publication_date
        ) AS next_day_jobs

    FROM daily_jobs
)

SELECT
    *,
    jobs_published - previous_day_jobs
        AS daily_change,

    ROUND(
        100.0 *
        (jobs_published - previous_day_jobs)
        / NULLIF(previous_day_jobs, 0),
        2
    ) AS daily_change_percentage

FROM daily_comparison
ORDER BY publication_date;

--Query 5 — Seven-day rolling average
WITH daily_counts AS (
    SELECT
        (published_at AT TIME ZONE 'UTC')::DATE
            AS publication_date,
        COUNT(*) AS jobs_published
    FROM jobs
    GROUP BY 1
),

date_spine AS (
    SELECT generate_series(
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
            AS jobs_published
    FROM date_spine d
    LEFT JOIN daily_counts c
        ON d.publication_date = c.publication_date
)

SELECT
    publication_date,
    jobs_published,

    ROUND(
        AVG(jobs_published) OVER (
            ORDER BY publication_date
            ROWS BETWEEN 6 PRECEDING
            AND CURRENT ROW
        ),
        2
    ) AS rolling_7day_average,

    SUM(jobs_published) OVER (
        ORDER BY publication_date
        ROWS BETWEEN UNBOUNDED PRECEDING
        AND CURRENT ROW
    ) AS cumulative_jobs

FROM daily_jobs
ORDER BY publication_date;

--Query 6 — Cumulative skill coverage using Pareto analysis
WITH skill_counts AS (
    SELECT
        s.skill_name,
        COUNT(js.job_id) AS job_count

    FROM skills s

    JOIN job_skills js
        ON s.skill_id = js.skill_id

    GROUP BY s.skill_id, s.skill_name
)

SELECT
    skill_name,
    job_count,

    ROUND(
        100.0 * job_count /
        NULLIF(SUM(job_count) OVER (), 0),
        2
    ) AS mention_share,

    ROUND(
        100.0 * SUM(job_count) OVER (
            ORDER BY job_count DESC, skill_name
            ROWS BETWEEN UNBOUNDED PRECEDING
            AND CURRENT ROW
        ) /
        NULLIF(SUM(job_count) OVER (), 0),
        2
    ) AS cumulative_percentage
FROM skill_counts
ORDER BY job_count DESC, skill_name;

--Query 7 — Incremental ingestion performance
SELECT
    batch_id,
    ingested_at,
    raw_count,
    processed_count,
    duplicates_removed,

    LAG(processed_count) OVER (
        ORDER BY ingested_at, batch_id
    ) AS previous_batch_count,

    processed_count -
    LAG(processed_count) OVER (
        ORDER BY ingested_at, batch_id
    ) AS processed_count_change,

    ROUND(
        100.0 * duplicates_removed /
        NULLIF(raw_count, 0),
        2
    ) AS duplicate_percentage,

    SUM(processed_count) OVER (
        ORDER BY ingested_at, batch_id
        ROWS BETWEEN UNBOUNDED PRECEDING
        AND CURRENT ROW
    ) AS cumulative_processed
FROM ingestion_batches
ORDER BY ingested_at, batch_id;

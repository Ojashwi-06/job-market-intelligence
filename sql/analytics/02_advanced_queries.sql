--Query 1 — Companies with the most job listings
SELECT
    c.company_name,
    COUNT(j.job_id) AS total_jobs
FROM companies c
INNER JOIN jobs j
    ON c.company_id = j.company_id
GROUP BY c.company_id, c.company_name
ORDER BY total_jobs DESC, c.company_name
LIMIT 10;

--Query 2 — Companies with multiple India-eligible jobs
SELECT
    c.company_name,
    COUNT(j.job_id) AS eligible_jobs
FROM companies c
JOIN jobs j
    ON c.company_id = j.company_id
WHERE j.india_eligible = TRUE
GROUP BY c.company_id, c.company_name
HAVING COUNT(j.job_id) >= 2
ORDER BY eligible_jobs DESC;

--Query 3 — Jobs without detected skills
SELECT
    j.title,
    c.company_name,
    j.employment_type
FROM jobs j
JOIN companies c
    ON j.company_id = c.company_id
LEFT JOIN job_skills js
    ON j.job_id = js.job_id
WHERE js.job_id IS NULL
ORDER BY j.published_at DESC
LIMIT 15;

--Query 4 — Jobs paying above the average salary
SELECT
    j.title,
    c.company_name,
    j.currency,
    ROUND(j.annual_avg_salary, 2) AS annual_salary
FROM jobs j
JOIN companies c
    ON j.company_id = c.company_id
WHERE j.annual_avg_salary IS NOT NULL
AND j.currency IS NOT NULL
AND j.annual_avg_salary > (
    SELECT AVG(j2.annual_avg_salary)
    FROM jobs j2
    WHERE j2.currency = j.currency
)
ORDER BY j.currency, annual_salary DESC;

--Query 5 — Jobs requiring at least three technical skills
WITH job_skill_counts AS (
    SELECT
        job_id,
        COUNT(*) AS skill_count
    FROM job_skills
    GROUP BY job_id
)

SELECT
    j.title,
    c.company_name,
    sc.skill_count,
    j.india_eligible
FROM job_skill_counts sc
JOIN jobs j
    ON sc.job_id = j.job_id
JOIN companies c
    ON j.company_id = c.company_id
WHERE sc.skill_count >= 3
ORDER BY sc.skill_count DESC
LIMIT 15;

--Query 6 — Company-level intelligence
WITH company_job_stats AS (
    SELECT
        company_id,
        COUNT(*) AS total_jobs,

        COUNT(*) FILTER (
            WHERE india_eligible = TRUE
        ) AS india_jobs,

        COUNT(*) FILTER (
            WHERE salary_disclosed = TRUE
        ) AS salary_jobs

    FROM jobs
    GROUP BY company_id
),

company_skill_stats AS (
    SELECT
        j.company_id,
        COUNT(DISTINCT js.skill_id)
            AS distinct_skills
    FROM jobs j
    JOIN job_skills js
        ON j.job_id = js.job_id
    GROUP BY j.company_id
)

SELECT
    c.company_name,
    j.total_jobs,
    j.india_jobs,

    ROUND(
        100.0 * j.salary_jobs /
        NULLIF(j.total_jobs, 0),
        2
    ) AS salary_disclosure_pct,

    COALESCE(s.distinct_skills, 0)
        AS distinct_skills

FROM companies c
JOIN company_job_stats j
    ON c.company_id = j.company_id
LEFT JOIN company_skill_stats s
    ON c.company_id = s.company_id

ORDER BY
    j.total_jobs DESC,
    distinct_skills DESC

LIMIT 15;


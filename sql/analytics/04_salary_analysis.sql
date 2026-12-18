--Query 1 — Salary data availability
SELECT
    COUNT(*) AS total_jobs,

    COUNT(*) FILTER (
        WHERE salary_disclosed = TRUE
    ) AS salary_disclosed,

    COUNT(annual_min_salary) AS usable_min_salary,
    COUNT(annual_max_salary) AS usable_max_salary,
    COUNT(annual_avg_salary) AS usable_avg_salary,
    COUNT(*) FILTER (
        WHERE annual_avg_salary IS NOT NULL
        AND currency IS NOT NULL
    ) AS usable_salary_with_currency
FROM jobs;

--Query 2 — Average, minimum and maximum salary by currency
SELECT
    currency,
    COUNT(*) AS sample_size,

    ROUND(
        MIN(annual_avg_salary), 2
    ) AS minimum_salary,

    ROUND(
        AVG(annual_avg_salary), 2
    ) AS average_salary,

    ROUND(
        MAX(annual_avg_salary), 2
    ) AS maximum_salary

FROM jobs
WHERE annual_avg_salary IS NOT NULL
AND currency IS NOT NULL

GROUP BY currency
ORDER BY sample_size DESC;

--Query 3 — Median and salary percentiles
SELECT
    currency,
    COUNT(*) AS sample_size,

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

    ROUND((
        PERCENTILE_CONT(0.90)
        WITHIN GROUP (
            ORDER BY annual_avg_salary
        )
    )::NUMERIC, 2) AS p90_salary

FROM jobs
WHERE annual_avg_salary IS NOT NULL
AND currency IS NOT NULL

GROUP BY currency
ORDER BY sample_size DESC;

--Query 4 — Salary variability
SELECT
    currency,
    COUNT(*) AS sample_size,

    ROUND(
        AVG(annual_avg_salary), 2
    ) AS mean_salary,

    ROUND(
        STDDEV_SAMP(annual_avg_salary), 2
    ) AS salary_stddev,

    ROUND(
        100.0 * STDDEV_SAMP(annual_avg_salary)
        / NULLIF(AVG(annual_avg_salary), 0),
        2
    ) AS coefficient_of_variation

FROM jobs
WHERE annual_avg_salary IS NOT NULL
AND currency IS NOT NULL

GROUP BY currency
HAVING COUNT(*) >= 5
ORDER BY sample_size DESC;

--Query 5 — USD salary distribution
WITH salary_buckets AS (

    SELECT
        CASE
            WHEN annual_avg_salary < 50000
                THEN 'Below 50K'

            WHEN annual_avg_salary < 100000
                THEN '50K-100K'

            WHEN annual_avg_salary < 150000
                THEN '100K-150K'

            WHEN annual_avg_salary < 200000
                THEN '150K-200K'

            ELSE '200K+'

        END AS salary_range

    FROM jobs

    WHERE currency = 'USD'
    AND annual_avg_salary IS NOT NULL
)

SELECT
    salary_range,
    COUNT(*) AS job_count,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            (SELECT COUNT(*) FROM salary_buckets),
            0
        ),
        2
    ) AS percentage

FROM salary_buckets

GROUP BY salary_range

ORDER BY MIN(
    CASE salary_range
        WHEN 'Below 50K' THEN 1
        WHEN '50K-100K' THEN 2
        WHEN '100K-150K' THEN 3
        WHEN '150K-200K' THEN 4
        ELSE 5
    END
);

--Query 6 — Highest-paying data engineering jobs
SELECT
    j.title,
    c.company_name,
    j.currency,
    j.annual_min_salary,
    j.annual_max_salary,
    j.annual_avg_salary,
    j.india_eligible

FROM jobs j
JOIN companies c
    ON j.company_id = c.company_id

WHERE j.title ~* (
    'data engineer|data engineering|'
    'data architect|data platform|'
    'etl developer|analytics engineer'
)
AND j.currency = 'USD'
AND j.annual_avg_salary IS NOT NULL

ORDER BY j.annual_avg_salary DESC
LIMIT 10;

--Query 7 — Salary analysis for India-eligible jobs
SELECT
    currency,
    COUNT(*) AS sample_size,

    ROUND(
        MIN(annual_avg_salary), 2
    ) AS minimum_salary,

    ROUND(
        AVG(annual_avg_salary), 2
    ) AS average_salary,

    ROUND((
        PERCENTILE_CONT(0.5)
        WITHIN GROUP (
            ORDER BY annual_avg_salary
        )
    )::NUMERIC, 2) AS median_salary,

    ROUND(
        MAX(annual_avg_salary), 2
    ) AS maximum_salary

FROM jobs
WHERE india_eligible = TRUE
AND annual_avg_salary IS NOT NULL
AND currency IS NOT NULL

GROUP BY currency
ORDER BY sample_size DESC;

--Query 8 — Salary outlier detection using IQR
WITH salary_quartiles AS (

    SELECT
        currency,

        PERCENTILE_CONT(0.25)
        WITHIN GROUP (
            ORDER BY annual_avg_salary
        ) AS q1,

        PERCENTILE_CONT(0.75)
        WITHIN GROUP (
            ORDER BY annual_avg_salary
        ) AS q3

    FROM jobs

    WHERE annual_avg_salary IS NOT NULL
    AND currency IS NOT NULL

    GROUP BY currency

    HAVING COUNT(*) >= 10
),

salary_bounds AS (

    SELECT
        currency,
        q1,
        q3,

        q1 - 1.5 * (q3 - q1)
            AS lower_bound,

        q3 + 1.5 * (q3 - q1)
            AS upper_bound

    FROM salary_quartiles
)

SELECT
    j.title,
    c.company_name,
    j.currency,
    j.annual_avg_salary,

    ROUND(
        b.lower_bound::NUMERIC, 2
    ) AS lower_bound,

    ROUND(
        b.upper_bound::NUMERIC, 2
    ) AS upper_bound,

    CASE
        WHEN j.annual_avg_salary < b.lower_bound
            THEN 'Low outlier'
        ELSE 'High outlier'
    END AS outlier_type

FROM jobs j
JOIN companies c
    ON j.company_id = c.company_id

JOIN salary_bounds b
    ON j.currency = b.currency

WHERE j.annual_avg_salary < b.lower_bound
   OR j.annual_avg_salary > b.upper_bound

ORDER BY j.currency, j.annual_avg_salary DESC;
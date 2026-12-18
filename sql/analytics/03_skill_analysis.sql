--Query 1 — Top 15 most demanded technical skills
--Business question: Which technologies are mentioned most frequently in our collected job listings?
SELECT
    s.skill_name,
    COUNT(js.job_id) AS job_count,

    ROUND(
        100.0 * COUNT(js.job_id) /
        NULLIF((SELECT COUNT(*) FROM jobs), 0),
        2
    ) AS market_percentage

FROM skills s
JOIN job_skills js
    ON s.skill_id = js.skill_id

GROUP BY s.skill_id, s.skill_name

ORDER BY job_count DESC, s.skill_name

LIMIT 15;

--Query 2 — Most demanded skills for India-eligible jobs
SELECT
    s.skill_name,
    COUNT(j.job_id) AS job_count,

    ROUND(
        100.0 * COUNT(j.job_id) /
        NULLIF((
            SELECT COUNT(*)
            FROM jobs
            WHERE india_eligible = TRUE
        ), 0),
        2
    ) AS demand_percentage

FROM skills s

JOIN job_skills js
    ON s.skill_id = js.skill_id

JOIN jobs j
    ON js.job_id = j.job_id

WHERE j.india_eligible = TRUE

GROUP BY s.skill_id, s.skill_name

ORDER BY job_count DESC, s.skill_name

LIMIT 15;

--Query 3 — Data engineering skill demand
SELECT
    s.skill_name,
    COUNT(js.job_id) AS job_count

FROM skills s

LEFT JOIN job_skills js
    ON s.skill_id = js.skill_id

WHERE s.skill_name IN (
    'Python',
    'SQL',
    'PostgreSQL',
    'Apache Spark',
    'Apache Kafka',
    'Apache Airflow',
    'ETL',
    'Data Warehousing',
    'Data Modeling',
    'Databricks',
    'Snowflake',
    'Docker',
    'AWS',
    'Azure',
    'GCP',
    'dbt'
)

GROUP BY s.skill_id, s.skill_name

ORDER BY job_count DESC, s.skill_name;

--Query 4 — Skill combinations using self-joins
--Business question: Which technical skills frequently appear together?
SELECT
    s1.skill_name AS skill_1,
    s2.skill_name AS skill_2,
    COUNT(*) AS jobs_together

FROM job_skills js1

JOIN job_skills js2
    ON js1.job_id = js2.job_id
    AND js1.skill_id < js2.skill_id

JOIN skills s1
    ON js1.skill_id = s1.skill_id

JOIN skills s2
    ON js2.skill_id = s2.skill_id

GROUP BY
    s1.skill_id,
    s1.skill_name,
    s2.skill_id,
    s2.skill_name

HAVING COUNT(*) >= 2

ORDER BY jobs_together DESC, skill_1, skill_2

LIMIT 20;

--Query 5 — Technical skills associated with data engineering roles
WITH data_engineering_jobs AS (

    SELECT job_id, title
    FROM jobs

    WHERE title ~* (
        'data engineer|data engineering|'
        'data architect|data platform|'
        'etl developer|analytics engineer'
    )
)

SELECT
    s.skill_name,
    COUNT(de.job_id) AS job_count

FROM data_engineering_jobs de

JOIN job_skills js
    ON de.job_id = js.job_id

JOIN skills s
    ON js.skill_id = s.skill_id

GROUP BY s.skill_id, s.skill_name

ORDER BY job_count DESC, s.skill_name

LIMIT 20;

--Query 6 — Skill count distribution
--Business question: How many detected technical skills are typically associated with a job?
WITH job_skill_counts AS (

    SELECT
        j.job_id,
        COUNT(js.skill_id) AS skill_count

    FROM jobs j

    LEFT JOIN job_skills js
        ON j.job_id = js.job_id

    GROUP BY j.job_id
),

skill_buckets AS (

    SELECT
        CASE
            WHEN skill_count = 0 THEN '0'
            WHEN skill_count <= 3 THEN '1-3'
            WHEN skill_count <= 6 THEN '4-6'
            WHEN skill_count <= 10 THEN '7-10'
            ELSE '11+'
        END AS skill_range

    FROM job_skill_counts
)

SELECT
    skill_range,
    COUNT(*) AS job_count,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF((SELECT COUNT(*) FROM jobs), 0),
        2
    ) AS percentage

FROM skill_buckets

GROUP BY skill_range

ORDER BY MIN(
    CASE skill_range
        WHEN '0' THEN 1
        WHEN '1-3' THEN 2
        WHEN '4-6' THEN 3
        WHEN '7-10' THEN 4
        ELSE 5
    END
);

--Query 7 — Skill category distribution
SELECT
    category.skill_category,
    COUNT(DISTINCT j.job_id) AS job_count

FROM jobs j

CROSS JOIN LATERAL
    UNNEST(j.skill_categories)
    AS category(skill_category)

GROUP BY category.skill_category

ORDER BY job_count DESC;
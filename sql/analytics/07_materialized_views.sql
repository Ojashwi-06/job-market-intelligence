--materialized view -skill combination
CREATE MATERIALIZED VIEW IF NOT EXISTS
analytics.mv_skill_combinations AS

SELECT
    s1.skill_id AS skill_1_id,
    s2.skill_id AS skill_2_id,
    s1.skill_name AS skill_1,
    s2.skill_name AS skill_2,

    COUNT(*) AS jobs_together
FROM public.job_skills js1
JOIN public.job_skills js2
    ON js1.job_id = js2.job_id
    AND js1.skill_id < js2.skill_id

JOIN public.skills s1
    ON js1.skill_id = s1.skill_id

JOIN public.skills s2
    ON js2.skill_id = s2.skill_id
GROUP BY
    s1.skill_id,
    s2.skill_id,
    s1.skill_name,
    s2.skill_name

HAVING COUNT(*) >= 2
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS
idx_mv_skill_combinations_unique

ON analytics.mv_skill_combinations (
    skill_1_id,
    skill_2_id
);

CREATE INDEX IF NOT EXISTS
idx_mv_skill_combinations_demand

ON analytics.mv_skill_combinations (
    jobs_together DESC
);

SELECT
    skill_1,
    skill_2,
    jobs_together
FROM analytics.mv_skill_combinations
ORDER BY jobs_together DESC, skill_1, skill_2
LIMIT 10;

--materialized view-data engineering skill intelligence
CREATE MATERIALIZED VIEW IF NOT EXISTS
analytics.mv_data_engineering_skills AS

WITH data_engineering_jobs AS (

    SELECT job_id
    FROM public.jobs

    WHERE title ~* (
        'data engineer|data engineering|'
        'data architect|data platform|'
        'etl developer|analytics engineer'
    )
)

SELECT
    s.skill_id,
    s.skill_name,
    COUNT(de.job_id) AS job_count,
    ROUND(
        100.0 * COUNT(de.job_id) /
        NULLIF((
            SELECT COUNT(*)
            FROM data_engineering_jobs
        ), 0),
        2
    ) AS demand_percentage

FROM data_engineering_jobs de
JOIN public.job_skills js
    ON de.job_id = js.job_id

JOIN public.skills s
    ON js.skill_id = s.skill_id
GROUP BY s.skill_id, s.skill_name
WITH DATA;

CREATE UNIQUE INDEX IF NOT EXISTS
idx_mv_de_skills_unique

ON analytics.mv_data_engineering_skills (
    skill_id
);

SELECT *
FROM analytics.mv_data_engineering_skills
ORDER BY job_count DESC, skill_name
LIMIT 10;

REFRESH MATERIALIZED VIEW CONCURRENTLY
analytics.mv_skill_combinations;

REFRESH MATERIALIZED VIEW CONCURRENTLY
analytics.mv_data_engineering_skills;

--verify analytical objects
SELECT
    schemaname,
    viewname AS object_name,
    'View' AS object_type
FROM pg_views
WHERE schemaname = 'analytics'
UNION ALL
SELECT
    schemaname,
    matviewname AS object_name,
    'Materialized View' AS object_type

FROM pg_matviews
WHERE schemaname = 'analytics'
ORDER BY object_type, object_name;

--verify gold layer record counts
SELECT
    'Job explorer' AS analytical_object,
    COUNT(*) AS record_count
FROM analytics.vw_job_explorer

UNION ALL
SELECT
    'Skill demand',
    COUNT(*)
FROM analytics.vw_skill_demand

UNION ALL
SELECT
    'Company intelligence',
    COUNT(*)
FROM analytics.vw_company_intelligence

UNION ALL
SELECT
    'Salary statistics',
    COUNT(*)
FROM analytics.vw_salary_statistics

UNION ALL
SELECT
    'Pipeline monitoring',
    COUNT(*)
FROM analytics.vw_pipeline_monitoring

UNION ALL
SELECT
    'Daily trends',
    COUNT(*)
FROM analytics.vw_daily_trends;
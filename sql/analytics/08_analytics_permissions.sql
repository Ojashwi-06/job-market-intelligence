GRANT USAGE ON SCHEMA analytics
TO job_pipeline_user;

GRANT SELECT ON ALL TABLES IN SCHEMA analytics
TO job_pipeline_user;

--Grant materialized view refresh permissions
GRANT MAINTAIN ON TABLE
analytics.mv_skill_combinations
TO job_pipeline_user;

GRANT MAINTAIN ON TABLE
analytics.mv_data_engineering_skills
TO job_pipeline_user;

--verify permissions
SELECT
    has_schema_privilege(
        'job_pipeline_user',
        'analytics',
        'USAGE'
    ) AS schema_access,

    has_table_privilege(
        'job_pipeline_user',
        'analytics.mv_skill_combinations',
        'MAINTAIN'
    ) AS skill_refresh_access,

    has_table_privilege(
        'job_pipeline_user',
        'analytics.mv_data_engineering_skills',
        'MAINTAIN'
    ) AS de_refresh_access;
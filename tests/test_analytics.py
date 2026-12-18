import pytest

from src.database.connection import get_connection


@pytest.fixture(scope="module")
def db():
    with get_connection() as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        yield conn


def scalar(db, query):
    return db.execute(query).fetchone()[0]


def test_analytical_objects_exist(db):
    expected = {
        "vw_market_overview",
        "vw_skill_demand",
        "vw_salary_statistics",
        "vw_company_intelligence",
        "vw_daily_trends",
        "vw_pipeline_monitoring",
        "vw_job_explorer",
        "mv_skill_combinations",
        "mv_data_engineering_skills",
    }

    rows = db.execute("""
        SELECT viewname
        FROM pg_views
        WHERE schemaname = 'analytics'

        UNION ALL

        SELECT matviewname
        FROM pg_matviews
        WHERE schemaname = 'analytics'
    """).fetchall()

    actual = {row[0] for row in rows}

    assert expected.issubset(actual)


def test_job_explorer_completeness(db):
    source = scalar(db, """
        SELECT COUNT(*) FROM public.jobs
    """)

    analytical = scalar(db, """
        SELECT COUNT(*)
        FROM analytics.vw_job_explorer
    """)

    assert source == analytical


def test_job_explorer_uniqueness(db):
    duplicates = scalar(db, """
        SELECT COUNT(*) - COUNT(DISTINCT job_id)
        FROM analytics.vw_job_explorer
    """)

    assert duplicates == 0


def test_market_overview(db):
    actual = db.execute("""
        SELECT
            total_jobs,
            total_companies,
            india_eligible_jobs,
            worldwide_jobs,
            salary_disclosed_jobs
        FROM analytics.vw_market_overview
    """).fetchone()

    expected = db.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT company_id),
            COUNT(*) FILTER (WHERE india_eligible),
            COUNT(*) FILTER (WHERE is_worldwide),
            COUNT(*) FILTER (WHERE salary_disclosed)
        FROM public.jobs
    """).fetchone()

    assert actual == expected


def test_skill_demand_reconciliation(db):
    source = scalar(db, """
        SELECT COUNT(*) FROM public.job_skills
    """)

    analytical = scalar(db, """
        SELECT COALESCE(SUM(total_jobs), 0)
        FROM analytics.vw_skill_demand
    """)

    assert source == analytical


def test_job_skill_array_consistency(db):
    invalid = scalar(db, """
        SELECT COUNT(*)
        FROM analytics.vw_job_explorer
        WHERE skill_count <> CARDINALITY(skills)
    """)

    assert invalid == 0


def test_company_job_reconciliation(db):
    source = scalar(db, """
        SELECT COUNT(*) FROM public.jobs
    """)

    analytical = scalar(db, """
        SELECT COALESCE(SUM(total_jobs), 0)
        FROM analytics.vw_company_intelligence
    """)

    assert source == analytical


def test_salary_sample_reconciliation(db):
    source = scalar(db, """
        SELECT COUNT(*)
        FROM public.jobs
        WHERE annual_avg_salary IS NOT NULL
        AND currency IS NOT NULL
    """)

    analytical = scalar(db, """
        SELECT COALESCE(SUM(sample_size), 0)
        FROM analytics.vw_salary_statistics
    """)

    assert source == analytical


def test_salary_percentile_order(db):
    invalid = scalar(db, """
        SELECT COUNT(*)
        FROM analytics.vw_salary_statistics
        WHERE NOT (
            minimum_salary <= p25_salary
            AND p25_salary <= median_salary
            AND median_salary <= p75_salary
            AND p75_salary <= maximum_salary
        )
    """)

    assert invalid == 0


def test_daily_trends_reconciliation(db):
    source = scalar(db, """
        SELECT COUNT(*) FROM public.jobs
    """)

    analytical = scalar(db, """
        SELECT COALESCE(SUM(jobs_published), 0)
        FROM analytics.vw_daily_trends
    """)

    assert source == analytical


def test_pipeline_monitoring_reconciliation(db):
    invalid = scalar(db, """
        SELECT COUNT(*)
        FROM analytics.vw_pipeline_monitoring
        WHERE raw_count <> accepted_count + rejected_count
        OR accepted_count <>
            processed_count + duplicates_removed
    """)

    assert invalid == 0


def test_materialized_skill_combinations(db):
    expected = db.execute("""
        SELECT
            js1.skill_id,
            js2.skill_id,
            COUNT(*)
        FROM public.job_skills js1
        JOIN public.job_skills js2
            ON js1.job_id = js2.job_id
            AND js1.skill_id < js2.skill_id
        GROUP BY js1.skill_id, js2.skill_id
        HAVING COUNT(*) >= 2
    """).fetchall()

    actual = db.execute("""
        SELECT
            skill_1_id,
            skill_2_id,
            jobs_together
        FROM analytics.mv_skill_combinations
    """).fetchall()

    assert set(expected) == set(actual)


def test_materialized_data_engineering_skills(db):
    expected = db.execute("""
        SELECT
            js.skill_id,
            COUNT(*)
        FROM public.jobs j
        JOIN public.job_skills js
            ON j.job_id = js.job_id
        WHERE j.title ~* (
            'data engineer|data engineering|'
            'data architect|data platform|'
            'etl developer|analytics engineer'
        )
        GROUP BY js.skill_id
    """).fetchall()

    actual = db.execute("""
        SELECT skill_id, job_count
        FROM analytics.mv_data_engineering_skills
    """).fetchall()

    assert set(expected) == set(actual)
import logging

import pandas as pd
import streamlit as st

from src.database.connection import get_connection

logger = logging.getLogger(__name__)


@st.cache_data(ttl=300, show_spinner=False)
def run_query(
    query: str,
    params: tuple = (),
) -> pd.DataFrame:
    """
    Execute a read-only SQL query and return
    the result as a pandas DataFrame.

    Results are cached for five minutes.
    """
    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    "SET TRANSACTION READ ONLY;"
                )

                cursor.execute(query, params)

                columns = [
                    column.name
                    for column in cursor.description
                ]

                rows = cursor.fetchall()

        return pd.DataFrame(
            rows,
            columns=columns,
        )

    except Exception:
        logger.exception("Database query failed.")
        raise


def clear_cache() -> None:
    """Clear cached dashboard query results."""
    run_query.clear()

def get_market_overview():
    return run_query("""
        SELECT *
        FROM analytics.vw_market_overview;
    """)


def get_skill_demand():
    return run_query("""
        SELECT *
        FROM analytics.vw_skill_demand
        ORDER BY demand_rank;
    """)


def get_salary_statistics():
    return run_query("""
        SELECT *
        FROM analytics.vw_salary_statistics
        ORDER BY sample_size DESC;
    """)


def get_company_intelligence():
    return run_query("""
        SELECT *
        FROM analytics.vw_company_intelligence
        ORDER BY total_jobs DESC, company_name;
    """)


def get_daily_trends():
    return run_query("""
        SELECT *
        FROM analytics.vw_daily_trends
        ORDER BY publication_date;
    """)


def get_pipeline_monitoring():
    return run_query("""
        SELECT *
        FROM analytics.vw_pipeline_monitoring
        ORDER BY ingested_at DESC;
    """)


def get_job_explorer():
    return run_query("""
        SELECT *
        FROM analytics.vw_job_explorer
        ORDER BY published_at DESC;
    """)


def get_skill_combinations():
    return run_query("""
        SELECT *
        FROM analytics.mv_skill_combinations
        ORDER BY jobs_together DESC;
    """)


def get_data_engineering_skills():
    return run_query("""
        SELECT *
        FROM analytics.mv_data_engineering_skills
        ORDER BY job_count DESC;
    """)
import os

import pytest

from src.database.connection import get_connection

from src.database.test_upsert_behavior import (
    test_upsert_behavior as verify_upsert,
)

from src.database.test_transaction import (
    test_transaction_rollback as verify_rollback,
)


pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("RUN_DB_TESTS") != "1",
        reason="Database integration tests disabled",
    ),
]


def test_database_connection():

    with get_connection() as conn:

        with conn.cursor() as cursor:

            cursor.execute("SELECT 1;")

            assert cursor.fetchone()[0] == 1


def test_database_schema():

    expected_tables = {
        "companies",
        "skills",
        "jobs",
        "job_skills",
        "ingestion_batches",
        "job_batches",
    }

    with get_connection() as conn:

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_type = 'BASE TABLE';
            """)

            actual_tables = {
                row[0]
                for row in cursor.fetchall()
            }

            assert expected_tables.issubset(
                actual_tables
            )


def test_job_uniqueness():

    with get_connection() as conn:

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    COUNT(*),
                    COUNT(DISTINCT job_id),
                    COUNT(DISTINCT guid)
                FROM jobs;
            """)

            total, unique_ids, unique_guids = (
                cursor.fetchone()
            )

            assert total > 0

            assert total == unique_ids
            assert total == unique_guids


def test_job_skill_integrity():

    with get_connection() as conn:

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT COUNT(*)
                FROM job_skills js
                LEFT JOIN jobs j
                    ON js.job_id = j.job_id
                LEFT JOIN skills s
                    ON js.skill_id = s.skill_id
                WHERE j.job_id IS NULL
                   OR s.skill_id IS NULL;
            """)

            assert cursor.fetchone()[0] == 0


def test_batch_reconciliation():

    with get_connection() as conn:

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT COUNT(*)
                FROM ingestion_batches
                WHERE raw_count !=
                    accepted_count + rejected_count
                OR accepted_count !=
                    processed_count + duplicates_removed;
            """)

            assert cursor.fetchone()[0] == 0


def test_batch_membership():

    with get_connection() as conn:

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    b.batch_id,
                    b.processed_count,
                    COUNT(jb.job_id)
                FROM ingestion_batches b
                LEFT JOIN job_batches jb
                    ON b.batch_id = jb.batch_id
                GROUP BY
                    b.batch_id,
                    b.processed_count;
            """)

            rows = cursor.fetchall()

            assert len(rows) > 0

            for batch_id, processed, actual in rows:

                assert processed == actual, (
                    f"Membership mismatch: {batch_id}"
                )


def test_observation_timestamps():

    with get_connection() as conn:

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT COUNT(*)
                FROM jobs
                WHERE first_seen_at > last_seen_at;
            """)

            assert cursor.fetchone()[0] == 0


def test_database_indexes():

    expected_indexes = {
        "idx_jobs_published_at",
        "idx_jobs_company_id",
        "idx_jobs_employment_type",
        "idx_jobs_currency_salary",
        "idx_jobs_india_published",
        "idx_job_skills_skill_id",
        "idx_job_batches_batch_id",
        "idx_jobs_categories",
    }

    with get_connection() as conn:

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT indexname
                FROM pg_indexes
                WHERE schemaname = 'public';
            """)

            actual_indexes = {
                row[0]
                for row in cursor.fetchall()
            }

            assert expected_indexes.issubset(
                actual_indexes
            )


def test_upsert_integration():

    verify_upsert()


def test_transaction_integration():

    verify_rollback()
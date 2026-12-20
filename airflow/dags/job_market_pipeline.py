import subprocess
import sys
from datetime import timedelta

import pendulum
from airflow.sdk import dag, task

def run_python(code, *args):

    subprocess.run(
        [sys.executable, "-c", code, *args],
        cwd="/opt/project",
        check=True,
    )

@dag(
    dag_id="job_market_intelligence",
    description="End-to-end job market intelligence ETL pipeline",
    start_date=pendulum.datetime(
        2026, 12, 19, tz="UTC"
    ),
    schedule="0 4 * * *",
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "job_market_pipeline",
        "retries": 2,
        "retry_delay": timedelta(minutes=2),
    },
    tags=[
        "data-engineering",
        "etl",
        "job-market",
        "postgresql",
    ],
)
def job_market_pipeline():

    @task(
        retries=0,
        execution_timeout=timedelta(minutes=15),
    )
    def extract_jobs():

        from src.ingestion.fetch_jobs import (
            run_pipeline,
        )

        batch_id = run_pipeline()

        print(f"Extraction completed: {batch_id}")

        return batch_id

    @task(
        execution_timeout=timedelta(minutes=10)
    )
    def transform_jobs(batch_id: str):

        run_python(
            """
import sys
from src.transformation.transform_jobs import run_transformation

run_transformation(sys.argv[1])
""",
            batch_id,
        )

        return batch_id

    @task
    def quality_gate(batch_id: str):

        from src.database.prepare_data import (
            load_processed_batch,
        )

        _, df, report = load_processed_batch(
            batch_id
        )

        print(f"Batch: {batch_id}")
        print(f"Quality: {report['overall_status']}")
        print(f"Verified records: {len(df)}")

        return batch_id

    @task(
        execution_timeout=timedelta(minutes=10)
    )
    def load_postgresql(batch_id: str):

        run_python(
            """
import sys
import logging

logging.basicConfig(level=logging.INFO)

from src.database.incremental_load import run_incremental_load

run_incremental_load(sys.argv[1])
""",
            batch_id,
        )

        return batch_id

    @task
    def refresh_gold_layer(batch_id: str):

        run_python(
            """
from src.database.refresh_analytics import refresh_analytics

refresh_analytics()
"""
        )

        return batch_id

    @task
    def validate_pipeline(batch_id: str):

        from src.database.connection import (
            get_connection,
        )

        with get_connection() as conn:

            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT processed_count, quality_status
                    FROM ingestion_batches
                    WHERE batch_id = %s;
                    """,
                    (batch_id,),
                )

                batch = cursor.fetchone()

                if batch is None:
                    raise RuntimeError(
                        "Batch not found in database."
                    )

                expected_count, quality_status = batch

                cursor.execute(
                    """
                    SELECT COUNT(*)
                    FROM job_batches
                    WHERE batch_id = %s;
                    """,
                    (batch_id,),
                )

                actual_count = cursor.fetchone()[0]

                if actual_count != expected_count:
                    raise RuntimeError(
                        "Batch membership count mismatch."
                    )

                if quality_status not in {
                    "PASS",
                    "PASS_WITH_WARNINGS",
                }:
                    raise RuntimeError(
                        "Invalid batch quality status."
                    )

                cursor.execute(
                    "SELECT COUNT(*) FROM jobs;"
                )

                total_jobs = cursor.fetchone()[0]

                cursor.execute(
                    """
                    SELECT total_jobs
                    FROM analytics.vw_market_overview;
                    """
                )

                analytics_jobs = cursor.fetchone()[0]

                if analytics_jobs != total_jobs:
                    raise RuntimeError(
                        "Analytics reconciliation failed."
                    )

        print("===== PIPELINE SUCCESS =====")
        print(f"Batch ID: {batch_id}")
        print(f"Quality status: {quality_status}")
        print(f"Batch records: {actual_count}")
        print(f"Total database jobs: {total_jobs}")

        return {
            "batch_id": batch_id,
            "quality_status": quality_status,
            "batch_records": actual_count,
            "total_jobs": total_jobs,
        }

    # Define task dependencies

    raw_batch = extract_jobs()

    processed_batch = transform_jobs(raw_batch)

    verified_batch = quality_gate(processed_batch)

    loaded_batch = load_postgresql(verified_batch)

    refreshed_batch = refresh_gold_layer(loaded_batch)

    validate_pipeline(refreshed_batch)


job_market_pipeline()
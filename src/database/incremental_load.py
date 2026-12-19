import logging
import time

from src.database.connection import get_connection

from src.database.prepare_data import (
    load_processed_batch,
    load_latest_processed_batch,
    parse_batch_timestamp,
    prepare_records,
    extract_companies,
    extract_skills,
    extract_job_skill_pairs,
)

from src.database.load_jobs import (
    prepare_batch_row,
    prepare_job_rows,
    get_table_counts,
)

from src.database.queries import (
    INSERT_BATCH,
    SELECT_COMPANIES,
    SELECT_SKILLS,
    UPSERT_COMPANY,
    UPSERT_SKILL,
    UPSERT_JOB,
    CHECK_BATCH_EXISTS,
    SELECT_LATEST_BATCH_TIME,
    DELETE_JOB_SKILLS,
    UPSERT_JOB_SKILL,
    UPSERT_JOB_BATCH,
)

logger = logging.getLogger(__name__)

def run_incremental_load(batch_id = None):

    start_time = time.perf_counter()

    logger.info("Starting incremental load")

    if batch_id is None:

       batch_id, df, report = (
        load_latest_processed_batch()
       )

    else:

       batch_id, df, report = (
        load_processed_batch(batch_id)
       )

    logger.info("Loading batch: %s", batch_id)

    records = prepare_records(df)

    companies = extract_companies(records)
    skills = extract_skills(records)

    job_skill_pairs = (
        extract_job_skill_pairs(records)
    )

    ingested_at = parse_batch_timestamp(batch_id)

    batch_row = prepare_batch_row(
        batch_id,
        report,
    )

    job_ids = [
        record["job_id"]
        for record in records
    ]

    with get_connection() as conn:

        with conn.cursor() as cursor:

            # Serialize incremental loader executions.
            cursor.execute(
                "SELECT pg_advisory_xact_lock(%s);",
                (20261217,),
            )

            # 1. Prevent repeated batch loading.
            cursor.execute(
                CHECK_BATCH_EXISTS,
                (batch_id,),
            )

            if cursor.fetchone()[0]:

                logger.info(
                    "Batch already loaded: %s",
                    batch_id,
                )

                logger.info(
                    "Skipping duplicate batch safely."
                )

                return batch_id

            # 2. Prevent out-of-order loading.
            cursor.execute(
                SELECT_LATEST_BATCH_TIME
            )

            latest_time = cursor.fetchone()[0]

            if (
                latest_time is not None
                and ingested_at < latest_time
            ):
                raise RuntimeError(
                    "Out-of-order batch detected."
                )

            before_counts = get_table_counts(
                cursor
            )

            # Identify existing jobs.
            cursor.execute(
                """
                SELECT job_id
                FROM jobs
                WHERE job_id = ANY(
                    %s::char(64)[]
                );
                """,
                (job_ids,),
            )

            existing_ids = {
                row[0]
                for row in cursor.fetchall()
            }

            new_jobs = (
                len(job_ids) - len(existing_ids)
            )

            logger.info(
                "New jobs: %d", new_jobs
            )

            logger.info(
                "Existing jobs: %d",
                len(existing_ids),
            )

            # 3. Register batch.
            cursor.execute(
                INSERT_BATCH,
                batch_row,
            )

            # 4. Upsert companies.
            cursor.executemany(
                UPSERT_COMPANY,
                companies,
            )

            # 5. Upsert skills.
            cursor.executemany(
                UPSERT_SKILL,
                [(skill,) for skill in skills],
            )

            # Retrieve identifiers.
            cursor.execute(SELECT_COMPANIES)

            company_mapping = dict(
                cursor.fetchall()
            )

            cursor.execute(SELECT_SKILLS)

            skill_mapping = dict(
                cursor.fetchall()
            )

            # 6. Upsert jobs.
            job_rows = prepare_job_rows(
                records,
                company_mapping,
                ingested_at,
            )

            cursor.executemany(
                UPSERT_JOB,
                job_rows,
            )

            # 7. Refresh skill relationships.
            cursor.execute(
                DELETE_JOB_SKILLS,
                (job_ids,),
            )

            skill_rows = [
                (job_id, skill_mapping[skill])
                for job_id, skill
                in job_skill_pairs
            ]

            cursor.executemany(
                UPSERT_JOB_SKILL,
                skill_rows,
            )

            # 8. Preserve batch membership.
            batch_rows = [
                (job_id, batch_id)
                for job_id in job_ids
            ]

            cursor.executemany(
                UPSERT_JOB_BATCH,
                batch_rows,
            )

            # 9. Verify database counts.
            after_counts = get_table_counts(
                cursor
            )

            expected_jobs = (
                before_counts["jobs"] + new_jobs
            )

            if after_counts["jobs"] != expected_jobs:
                raise RuntimeError(
                    "Job count verification failed."
                )

            expected_batches = (
                before_counts["ingestion_batches"]
                + 1
            )

            if (
                after_counts["ingestion_batches"]
                != expected_batches
            ):
                raise RuntimeError(
                    "Batch count verification failed."
                )

            expected_memberships = (
                before_counts["job_batches"]
                + len(job_ids)
            )

            if (
                after_counts["job_batches"]
                != expected_memberships
            ):
                raise RuntimeError(
                    "Batch membership verification failed."
                )

            logger.info(
                "All database count checks passed"
            )

    logger.info(
        "Transaction committed successfully"
    )

    logger.info("===== INCREMENTAL LOAD SUMMARY =====")

    logger.info("New jobs: %d", new_jobs)

    logger.info(
        "Existing jobs processed: %d",
        len(existing_ids),
    )

    for table, count in after_counts.items():
        logger.info("%s: %d", table, count)

    logger.info(
        "Execution time: %.3f seconds",
        time.perf_counter() - start_time,
    )
    return batch_id

if __name__ == "__main__":
    run_incremental_load()
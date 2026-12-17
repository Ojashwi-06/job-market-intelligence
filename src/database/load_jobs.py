import logging
import time
from decimal import Decimal

from src.config import LOG_DIR

from src.database.connection import get_connection

from src.database.prepare_data import (
    load_latest_processed_batch,
    parse_batch_timestamp,
    prepare_records,
    extract_companies,
    extract_skills,
    extract_job_skill_pairs,
)

from src.database.queries import (
    INSERT_BATCH,
    INSERT_COMPANY,
    INSERT_SKILL,
    SELECT_COMPANIES,
    SELECT_SKILLS,
    INSERT_JOB,
    INSERT_JOB_SKILL,
    INSERT_JOB_BATCH,
)


LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_DIR / "database_load.log",
            encoding="utf-8",
        ),
        logging.StreamHandler(),
    ],
    force=True,
)

logger = logging.getLogger(__name__)


TABLES = [
    "ingestion_batches",
    "companies",
    "skills",
    "jobs",
    "job_skills",
    "job_batches",
]


SALARY_FIELDS = [
    "min_salary",
    "max_salary",
    "annual_min_salary",
    "annual_max_salary",
    "annual_avg_salary",
]


def get_table_counts(cursor):

    counts = {}

    for table in TABLES:

        cursor.execute(
            f"SELECT COUNT(*) FROM {table};"
        )

        counts[table] = cursor.fetchone()[0]

    return counts


def prepare_batch_row(batch_id, report):

    counts = report["record_counts"]

    raw = counts["raw"]
    accepted = counts["accepted"]
    rejected = counts["rejected"]
    duplicates = counts["duplicates_removed"]
    processed = counts["processed"]

    if raw != accepted + rejected:
        raise ValueError(
            "Raw record reconciliation failed."
        )

    if accepted != processed + duplicates:
        raise ValueError(
            "Processed record reconciliation failed."
        )

    return (
        batch_id,
        parse_batch_timestamp(batch_id),
        raw,
        accepted,
        rejected,
        duplicates,
        processed,
        report["overall_status"],
    )


def prepare_job_rows(
    records,
    company_mapping,
    ingested_at,
):

    job_rows = []

    for record in records:

        row = record.copy()

        row["company_id"] = company_mapping[
            record["company_slug"]
        ]

        row["first_seen_at"] = ingested_at
        row["last_seen_at"] = ingested_at

        for field in SALARY_FIELDS:

            if row[field] is not None:
                row[field] = Decimal(
                    str(row[field])
                )

        job_rows.append(row)

    return job_rows


def run_database_load():

    start_time = time.perf_counter()

    logger.info("Starting database load")

    batch_id, df, report = (
        load_latest_processed_batch()
    )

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

    expected_counts = {
        "ingestion_batches": 1,
        "companies": len(companies),
        "skills": len(skills),
        "jobs": len(records),
        "job_skills": len(job_skill_pairs),
        "job_batches": len(records),
    }

    logger.info("Batch: %s", batch_id)
    logger.info("Jobs to load: %d", len(records))

    try:

        with get_connection() as conn:

            with conn.cursor() as cursor:

                # Initial load requires empty tables.
                initial_counts = get_table_counts(
                    cursor
                )

                if any(initial_counts.values()):
                    raise RuntimeError(
                        "Database is not empty. "
                        "Initial loading is allowed "
                        "only once."
                    )

                # 1. Register ingestion batch.
                cursor.execute(
                    INSERT_BATCH,
                    batch_row,
                )

                logger.info(
                    "Ingestion batch inserted"
                )

                # 2. Insert companies.
                cursor.executemany(
                    INSERT_COMPANY,
                    companies,
                )

                logger.info(
                    "Companies inserted: %d",
                    len(companies),
                )

                # 3. Insert skills.
                cursor.executemany(
                    INSERT_SKILL,
                    [(skill,) for skill in skills],
                )

                logger.info(
                    "Skills inserted: %d",
                    len(skills),
                )

                # Retrieve generated identifiers.
                cursor.execute(SELECT_COMPANIES)

                company_mapping = dict(
                    cursor.fetchall()
                )

                cursor.execute(SELECT_SKILLS)

                skill_mapping = dict(
                    cursor.fetchall()
                )

                # 4. Insert jobs.
                job_rows = prepare_job_rows(
                    records,
                    company_mapping,
                    ingested_at,
                )

                cursor.executemany(
                    INSERT_JOB,
                    job_rows,
                )

                logger.info(
                    "Jobs inserted: %d",
                    len(job_rows),
                )

                # 5. Insert job-skill relationships.
                skill_rows = [
                    (job_id, skill_mapping[skill])
                    for job_id, skill
                    in job_skill_pairs
                ]

                cursor.executemany(
                    INSERT_JOB_SKILL,
                    skill_rows,
                )

                logger.info(
                    "Job-skill relationships: %d",
                    len(skill_rows),
                )

                # 6. Insert job-batch relationships.
                batch_rows = [
                    (record["job_id"], batch_id)
                    for record in records
                ]

                cursor.executemany(
                    INSERT_JOB_BATCH,
                    batch_rows,
                )

                logger.info(
                    "Job-batch relationships: %d",
                    len(batch_rows),
                )

                # Verify counts before committing.
                actual_counts = get_table_counts(
                    cursor
                )

                for table, expected in (
                    expected_counts.items()
                ):

                    actual = actual_counts[table]

                    if actual != expected:
                        raise RuntimeError(
                            f"{table}: expected "
                            f"{expected}, got {actual}"
                        )

                logger.info(
                    "Database count verification passed"
                )

        # Successful context exit commits the transaction.
        logger.info(
            "Transaction committed successfully"
        )

    except Exception:

        logger.exception(
            "Database load failed. "
            "Transaction was not committed."
        )

        raise

    elapsed = time.perf_counter() - start_time

    logger.info("===== LOAD SUMMARY =====")

    for table, count in actual_counts.items():
        logger.info("%s: %d", table, count)

    logger.info(
        "Total database rows: %d",
        sum(actual_counts.values()),
    )

    logger.info(
        "Database load completed in %.3f seconds",
        elapsed,
    )


if __name__ == "__main__":
    run_database_load()
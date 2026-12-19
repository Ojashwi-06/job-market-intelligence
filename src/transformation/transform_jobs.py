
import logging
import time
import pandas as pd

from src.config import LOG_DIR, QUALITY_REPORT_DIR

from src.validation.validate_jobs import (
    load_batch,
    load_latest_batch,
    validate_records,
    save_rejected_records
)

from src.transformation.clean_jobs import clean_jobs

from src.transformation.deduplicate_jobs import (
    deduplicate_jobs
)

from src.transformation.enrich_jobs import enrich_jobs

from src.transformation.extract_skills import (
    enrich_with_skills
)

from src.transformation.storage import (
    save_csv,
    save_parquet,
    load_parquet,
    get_file_size_kb
)

from src.quality.quality_checks import (
    generate_quality_report
)

from src.quality.report import (
    save_quality_report
)


LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_DIR / "transformation.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ],
    force=True
)

logger = logging.getLogger(__name__)


def run_transformation(batch_id=None):

    start_time = time.perf_counter()

    logger.info("Starting transformation pipeline")

   # Step 1: Load raw batch

    if batch_id is None:

      batch_id, records = load_latest_batch()

    else:

      batch_id, records = load_batch(
        batch_id,
        require_manifest=True
      )

    # Invalidate any previous report before reprocessing

    quality_path = (
      QUALITY_REPORT_DIR /
      f"{batch_id}_quality.json"
    )

    quality_path.unlink(missing_ok=True)

    logger.info("Batch: %s", batch_id)
    logger.info("Raw records: %d", len(records))

    # Step 2: Schema validation

    accepted, rejected, errors = validate_records(
        records
    )

    save_rejected_records(rejected, batch_id)

    logger.info("Accepted: %d", len(accepted))
    logger.info("Rejected: %d", len(rejected))

    # Handle completely rejected batches

    if not accepted:

        failure_report = {
            "batch_id": batch_id,
            "overall_status": "FAIL",
            "reason": "No records passed validation",
            "record_counts": {
                "raw": len(records),
                "accepted": 0,
                "rejected": len(rejected),
                "processed": 0
            },
            "validation_errors": dict(errors)
        }

        save_quality_report(failure_report)

        raise RuntimeError(
            "No valid records available."
        )

    # Step 3: Data cleaning

    df = clean_jobs(accepted)

    logger.info(
        "Cleaning completed: %s",
        df.shape
    )

    # Step 4: Deduplication

    df, duplicates_removed = deduplicate_jobs(df)

    logger.info(
        "Duplicates removed: %d",
        duplicates_removed
    )

    # Step 5: Data enrichment

    df = enrich_jobs(df)

    logger.info("Data enrichment completed")

    # Step 6: Skill extraction

    df = enrich_with_skills(df)

    logger.info("Skill extraction completed")

    # Step 7: Data quality checks

    report = generate_quality_report(
        df=df,
        batch_id=batch_id,
        raw_count=len(records),
        rejected_count=len(rejected),
        duplicates_removed=duplicates_removed
    )


    logger.info(
        "Quality status: %s",
        report["overall_status"]
    )

    if report["overall_status"] == "FAIL":

        save_quality_report(report)

        raise RuntimeError(
            "Critical data quality checks failed."
        )

    if report["overall_status"] == "PASS_WITH_WARNINGS":

        logger.warning(
            "Quality checks passed with warnings."
        )

    # Step 8: Export processed data

    csv_path = save_csv(df, batch_id)

    parquet_path = save_parquet(df, batch_id)

    logger.info(
        "CSV saved: %s | %.2f KB",
        csv_path.name,
        get_file_size_kb(csv_path)
    )

    logger.info(
        "Parquet saved: %s | %.2f KB",
        parquet_path.name,
        get_file_size_kb(parquet_path)
    )

    # Step 9: Verify exported data

    csv_df = pd.read_csv(csv_path)

    parquet_df = load_parquet(parquet_path)

    if csv_df.shape != df.shape:
        raise RuntimeError(
            "CSV export shape mismatch."
        )

    if parquet_df.shape != df.shape:
        raise RuntimeError(
            "Parquet export shape mismatch."
        )

    if not parquet_df["job_id"].is_unique:
        raise RuntimeError(
            "Duplicate IDs in exported data."
        )

    # Publish quality report after export verification

    report_path = save_quality_report(report)
    elapsed = time.perf_counter() - start_time

    logger.info("Export verification passed")

    logger.info("Final records: %d", len(df))
    logger.info("Final columns: %d", len(df.columns))

    logger.info(
        "Quality report: %s",
        report_path.name
    )

    logger.info(
        "Pipeline completed in %.3f seconds",
        elapsed
    )

    return df


if __name__ == "__main__":

    try:

        run_transformation()

    except Exception:

        logger.exception(
            "Transformation pipeline failed"
        )

        raise

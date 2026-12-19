import re
import json
import logging
from collections import Counter

from pydantic import ValidationError

from src.config import (
    RAW_DATA_DIR,
    REJECTED_DATA_DIR,
    LOG_DIR
)

from src.validation.schemas import JobSchema


REJECTED_DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_DIR / "validation.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def load_batch(batch_id, require_manifest=True):

    if not re.fullmatch(
        r"jobs_\d{8}_\d{6}_\d{6}", batch_id
    ):
        raise ValueError(f"Invalid batch ID: {batch_id}")

    manifest_path = (
        RAW_DATA_DIR / f"{batch_id}_manifest.json"
    )

    manifest = None

    if manifest_path.exists():

        with open(
            manifest_path, "r", encoding="utf-8"
        ) as file:
            manifest = json.load(file)

        if manifest.get("batch_id") != batch_id:
            raise RuntimeError("Manifest batch ID mismatch.")

        if manifest.get("status") != "COMPLETE":
            raise RuntimeError("Batch is not complete.")

    elif require_manifest:

        raise FileNotFoundError(
            f"Completion manifest missing: {batch_id}"
        )

    batch_files = sorted(
        RAW_DATA_DIR.glob(f"{batch_id}_page_*.json")
    )

    if not batch_files:
        raise FileNotFoundError(
            f"No raw files found for batch: {batch_id}"
        )

    if manifest is not None:

        expected_files = [
            f"{batch_id}_page_{page:03d}.json"
            for page in range(
                1, manifest["pages_saved"] + 1
            )
        ]

        actual_files = [
            path.name for path in batch_files
        ]

        if actual_files != expected_files:
            raise RuntimeError(
                "Raw batch page reconciliation failed."
            )

    records = []

    for file_path in batch_files:

        with open(
            file_path, "r", encoding="utf-8"
        ) as file:
            data = json.load(file)

        if not isinstance(data.get("jobs"), list):
            raise ValueError(
                f"Invalid jobs field: {file_path.name}"
            )

        for index, job in enumerate(data["jobs"]):

            records.append({
                "source_file": file_path.name,
                "record_index": index,
                "record": job
            })

    if not records:
        raise ValueError("Raw batch contains no records.")

    if manifest is not None:

        if len(records) != manifest["total_records"]:
            raise RuntimeError(
                "Raw batch record count mismatch."
            )

    logger.info(
        "Loaded batch %s | Pages: %d | Records: %d",
        batch_id,
        len(batch_files),
        len(records)
    )

    return batch_id, records


def load_latest_batch():

    manifests = sorted(
        RAW_DATA_DIR.glob("jobs_*_manifest.json")
    )

    if manifests:

        batch_id = manifests[-1].stem.removesuffix(
            "_manifest"
        )

        return load_batch(
            batch_id,
            require_manifest=True
        )

    # Backward compatibility for historical batches
    files = sorted(
        RAW_DATA_DIR.glob("jobs_*_page_*.json")
    )

    if not files:
        raise FileNotFoundError(
            "No paginated raw data files found."
        )

    batch_id = files[-1].stem.split("_page_")[0]

    logger.warning(
        "No manifests found. Loading legacy batch: %s",
        batch_id
    )

    return load_batch(
        batch_id,
        require_manifest=False
    )

def validate_records(records):

    accepted = []
    rejected = []
    error_counts = Counter()

    for item in records:

        try:

            validated_job = JobSchema.model_validate(
                item["record"]
            )

            accepted.append(
                validated_job.model_dump()
            )

        except ValidationError as error:

            errors = error.errors(
                include_context=False,
                include_url=False,
                include_input=False
            )

            rejected.append({
                "source_file": item["source_file"],
                "record_index": item["record_index"],
                "record": item["record"],
                "errors": errors
            })

            for issue in errors:

                field = ".".join(
                    str(part) for part in issue["loc"]
                ) or "model"

                error_counts[
                    f"{field}: {issue['type']}"
                ] += 1

    return accepted, rejected, error_counts


def save_rejected_records(rejected, batch_id):

    file_path = (
        REJECTED_DATA_DIR /
        f"{batch_id}_rejected.json"
    )

    temp_path = file_path.with_suffix(".tmp")

    with open(
        temp_path, "w", encoding="utf-8"
    ) as file:

        json.dump(
            rejected,
            file,
            indent=2,
            ensure_ascii=False
        )

    temp_path.replace(file_path)

    logger.info(
        "Rejected records saved: %s",
        file_path.name
    )

def run_validation(batch_id=None):

    if batch_id is None:

        batch_id, records = load_latest_batch()

    else:

        batch_id, records = load_batch(
            batch_id,
            require_manifest=True
        )

    logger.info("Validating batch: %s", batch_id)

    accepted, rejected, error_counts = (
        validate_records(records)
    )

    save_rejected_records(rejected, batch_id)

    total = len(records)

    acceptance_rate = (
        len(accepted) / total * 100
        if total else 0
    )

    logger.info("Total records: %d", total)

    logger.info(
        "Accepted records: %d", len(accepted)
    )

    logger.info(
        "Rejected records: %d", len(rejected)
    )

    logger.info(
        "Acceptance rate: %.2f%%",
        acceptance_rate
    )

    if error_counts:

        logger.info("Validation error summary:")

        for error, count in error_counts.most_common():

            logger.info("%s | Count: %d", error, count)

    else:

        logger.info("No validation errors detected.")

    return accepted, rejected


if __name__ == "__main__":
    run_validation()

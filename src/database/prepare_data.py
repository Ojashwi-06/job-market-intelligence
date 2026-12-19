import re
import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from src.config import (
    PROCESSED_DATA_DIR,
    QUALITY_REPORT_DIR,
)

from src.transformation.storage import load_parquet


def normalize_value(value):
    """
    Convert Pandas and NumPy values into
    PostgreSQL-compatible Python values.
    """

    if isinstance(value, (list, tuple, np.ndarray)):
        return [
            normalize_value(item)
            for item in value
        ]

    if value is None or pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()

    if isinstance(value, np.generic):
        return value.item()

    return value


def load_processed_batch(batch_id):
    """
    Load a specific processed Parquet dataset
    and verify its corresponding quality report.
    """

    if not re.fullmatch(
        r"jobs_\d{8}_\d{6}_\d{6}", batch_id
    ):
        raise ValueError(
            f"Invalid batch ID: {batch_id}"
        )

    parquet_path = (
        PROCESSED_DATA_DIR
        / f"{batch_id}_processed.parquet"
    )

    quality_path = (
        QUALITY_REPORT_DIR
        / f"{batch_id}_quality.json"
    )

    if not quality_path.exists():
        raise FileNotFoundError(
            f"Quality report missing: {quality_path}"
        )

    with open(
        quality_path,
        "r",
        encoding="utf-8"
    ) as file:
        quality_report = json.load(file)

    if quality_report["batch_id"] != batch_id:
        raise RuntimeError(
            "Quality report batch ID mismatch."
        )

    if quality_report["overall_status"] not in {
        "PASS",
        "PASS_WITH_WARNINGS",
    }:
        raise RuntimeError(
            "Batch failed data quality checks."
        )

    if not parquet_path.exists():
        raise FileNotFoundError(
            f"Processed dataset missing: {parquet_path}"
        )

    df = load_parquet(parquet_path)

    expected_count = quality_report[
        "record_counts"
    ]["processed"]

    if df.empty:
        raise RuntimeError(
            "Processed dataset is empty."
        )

    if len(df) != expected_count:
        raise RuntimeError(
            "Processed record count mismatch."
        )

    if df["job_id"].isna().any():
        raise RuntimeError(
            "Missing job IDs detected."
        )

    if not df["job_id"].is_unique:
        raise RuntimeError(
            "Duplicate job IDs detected."
        )

    return batch_id, df, quality_report


def load_latest_processed_batch():
    """
    Load the latest processed Parquet dataset.
    Preserves compatibility with manual execution.
    """

    files = sorted(
        PROCESSED_DATA_DIR.glob(
            "jobs_*_processed.parquet"
        )
    )

    if not files:
        raise FileNotFoundError(
            "No processed Parquet files found."
        )

    batch_id = files[-1].stem.removesuffix(
        "_processed"
    )

    return load_processed_batch(batch_id)

def parse_batch_timestamp(batch_id):
    """
    Extract the UTC ingestion timestamp
    from the batch identifier.
    """

    timestamp = batch_id.removeprefix("jobs_")

    return datetime.strptime(
        timestamp,
        "%Y%m%d_%H%M%S_%f",
    ).replace(tzinfo=timezone.utc)


def prepare_records(df):
    """
    Convert the DataFrame into normalized
    Python dictionaries.
    """

    records = df.to_dict(orient="records")

    return [
        {
            key: normalize_value(value)
            for key, value in record.items()
        }
        for record in records
    ]


def extract_companies(records):
    """
    Extract unique companies using company_slug.
    """

    companies = {}

    for record in records:

        slug = record["company_slug"]
        name = record["company_name"]

        companies[slug] = name

    return sorted(companies.items())


def extract_skills(records):
    """
    Extract distinct technical skills.
    """

    skills = {
        skill
        for record in records
        for skill in record["skills"]
    }

    return sorted(skills)


def extract_job_skill_pairs(records):
    """
    Extract unique job-skill relationships.
    """

    pairs = {
        (record["job_id"], skill)
        for record in records
        for skill in record["skills"]
    }

    return sorted(pairs)
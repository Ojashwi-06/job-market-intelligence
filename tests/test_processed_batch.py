
import json

from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from src.database import prepare_data as preparation
from src.transformation import storage


BATCH_ID = "jobs_20261220_100000_123456"
NEW_BATCH_ID = "jobs_20261220_110000_123456"


@pytest.fixture
def directories(tmp_path, monkeypatch):

    processed_dir = tmp_path / "processed"
    quality_dir = tmp_path / "quality"

    processed_dir.mkdir()
    quality_dir.mkdir()

    monkeypatch.setattr(
        preparation,
        "PROCESSED_DATA_DIR",
        processed_dir
    )

    monkeypatch.setattr(
        preparation,
        "QUALITY_REPORT_DIR",
        quality_dir
    )

    monkeypatch.setattr(
        storage,
        "PROCESSED_DATA_DIR",
        processed_dir
    )

    return processed_dir, quality_dir


@pytest.fixture
def valid_df():

    return pd.DataFrame([
        {
            "job_id": "job-1",
            "guid": "guid-1",
            "title": "Data Engineer",
            "company_slug": "company-a",
            "company_name": "Company A",
            "skills": ["Python", "SQL"],
            "annual_avg_salary": 100000.0
        },
        {
            "job_id": "job-2",
            "guid": "guid-2",
            "title": "Backend Engineer",
            "company_slug": "company-b",
            "company_name": "Company B",
            "skills": ["Python", "Docker"],
            "annual_avg_salary": 90000.0
        },
        {
            "job_id": "job-3",
            "guid": "guid-3",
            "title": "Analytics Engineer",
            "company_slug": "company-a",
            "company_name": "Company A",
            "skills": ["SQL", "Python"],
            "annual_avg_salary": 95000.0
        }
    ])


def write_quality_report(
    quality_dir,
    batch_id=BATCH_ID,
    status="PASS",
    count=3,
    report_batch_id=None
):

    report = {
        "batch_id": report_batch_id or batch_id,
        "overall_status": status,
        "record_counts": {
            "processed": count
        }
    }

    path = quality_dir / f"{batch_id}_quality.json"

    path.write_text(
        json.dumps(report),
        encoding="utf-8"
    )

    return report


def create_batch(
    directories,
    df,
    batch_id=BATCH_ID,
    status="PASS",
    count=None
):

    _, quality_dir = directories

    storage.save_parquet(df, batch_id)

    return write_quality_report(
        quality_dir,
        batch_id=batch_id,
        status=status,
        count=len(df) if count is None else count
    )


# 1. Valid processed batch

def test_valid_processed_batch(
    directories,
    valid_df
):

    expected_report = create_batch(
        directories,
        valid_df
    )

    batch_id, df, report = (
        preparation.load_processed_batch(BATCH_ID)
    )

    assert batch_id == BATCH_ID
    assert len(df) == 3
    assert df["job_id"].is_unique
    assert report == expected_report

    assert df["skills"].iloc[0] == [
        "Python", "SQL"
    ]


# 2. Invalid batch identifiers

@pytest.mark.parametrize(
    "batch_id",
    [
        "invalid",
        "../invalid",
        "jobs_20261220",
        "jobs_20261220_100000"
    ]
)
def test_invalid_batch_id(batch_id):

    with pytest.raises(
        ValueError,
        match="Invalid batch ID"
    ):

        preparation.load_processed_batch(batch_id)


# 3. Missing quality report

def test_missing_quality_report(
    directories,
    valid_df
):

    storage.save_parquet(valid_df, BATCH_ID)

    with pytest.raises(
        FileNotFoundError,
        match="Quality report missing"
    ):

        preparation.load_processed_batch(BATCH_ID)


# 4. Missing processed dataset

def test_missing_processed_dataset(directories):

    _, quality_dir = directories

    write_quality_report(quality_dir)

    with pytest.raises(
        FileNotFoundError,
        match="Processed dataset missing"
    ):

        preparation.load_processed_batch(BATCH_ID)


# 5. Quality report identity mismatch

def test_quality_report_batch_mismatch(
    directories,
    valid_df
):

    _, quality_dir = directories

    storage.save_parquet(valid_df, BATCH_ID)

    write_quality_report(
        quality_dir,
        report_batch_id=NEW_BATCH_ID
    )

    with pytest.raises(
        RuntimeError,
        match="Quality report batch ID mismatch"
    ):

        preparation.load_processed_batch(BATCH_ID)


# 6. Invalid quality statuses

@pytest.mark.parametrize(
    "status",
    ["FAIL", "UNKNOWN", "PENDING"]
)
def test_invalid_quality_status(
    directories,
    valid_df,
    status
):

    create_batch(
        directories,
        valid_df,
        status=status
    )

    with pytest.raises(
        RuntimeError,
        match="Batch failed data quality checks"
    ):

        preparation.load_processed_batch(BATCH_ID)


# 7. Warning-level quality status is accepted

def test_quality_warnings_allowed(
    directories,
    valid_df
):

    create_batch(
        directories,
        valid_df,
        status="PASS_WITH_WARNINGS"
    )

    _, df, report = (
        preparation.load_processed_batch(BATCH_ID)
    )

    assert len(df) == 3

    assert report["overall_status"] == (
        "PASS_WITH_WARNINGS"
    )


# 8. Empty processed dataset

def test_empty_processed_dataset(
    directories,
    valid_df
):

    empty_df = valid_df.iloc[0:0].copy()

    create_batch(
        directories,
        empty_df
    )

    with pytest.raises(
        RuntimeError,
        match="Processed dataset is empty"
    ):

        preparation.load_processed_batch(BATCH_ID)


# 9. Record count mismatch

def test_processed_count_mismatch(
    directories,
    valid_df
):

    create_batch(
        directories,
        valid_df,
        count=10
    )

    with pytest.raises(
        RuntimeError,
        match="Processed record count mismatch"
    ):

        preparation.load_processed_batch(BATCH_ID)


# 10. Missing job identifiers

def test_missing_job_ids(
    directories,
    valid_df
):

    valid_df.loc[0, "job_id"] = None

    create_batch(directories, valid_df)

    with pytest.raises(
        RuntimeError,
        match="Missing job IDs detected"
    ):

        preparation.load_processed_batch(BATCH_ID)


# 11. Duplicate job identifiers

def test_duplicate_job_ids(
    directories,
    valid_df
):

    valid_df.loc[1, "job_id"] = "job-1"

    create_batch(directories, valid_df)

    with pytest.raises(
        RuntimeError,
        match="Duplicate job IDs detected"
    ):

        preparation.load_processed_batch(BATCH_ID)


# 12. Latest batch selection

def test_latest_processed_batch(
    directories,
    valid_df
):

    create_batch(
        directories,
        valid_df,
        batch_id=BATCH_ID
    )

    create_batch(
        directories,
        valid_df,
        batch_id=NEW_BATCH_ID
    )

    batch_id, df, report = (
        preparation.load_latest_processed_batch()
    )

    assert batch_id == NEW_BATCH_ID
    assert len(df) == 3


# 13. No processed datasets

def test_no_processed_batches(directories):

    with pytest.raises(
        FileNotFoundError,
        match="No processed Parquet files found"
    ):

        preparation.load_latest_processed_batch()


# 14. Latest invalid batch must not be loaded

def test_latest_invalid_batch(
    directories,
    valid_df
):

    create_batch(
        directories,
        valid_df,
        batch_id=BATCH_ID
    )

    create_batch(
        directories,
        valid_df,
        batch_id=NEW_BATCH_ID,
        status="FAIL"
    )

    with pytest.raises(
        RuntimeError,
        match="Batch failed data quality checks"
    ):

        preparation.load_latest_processed_batch()


# 15. Parse UTC batch timestamp

def test_parse_batch_timestamp():

    timestamp = preparation.parse_batch_timestamp(
        BATCH_ID
    )

    assert timestamp == datetime(
        2026, 12, 20,
        10, 0, 0, 123456,
        tzinfo=timezone.utc
    )


# 16. Invalid batch timestamp

def test_invalid_batch_timestamp():

    with pytest.raises(ValueError):

        preparation.parse_batch_timestamp(
            "invalid"
        )


# 17. Normalize missing values

@pytest.mark.parametrize(
    "value",
    [
        None,
        np.nan,
        pd.NA,
        pd.NaT
    ]
)
def test_normalize_missing_values(value):

    assert preparation.normalize_value(value) is None


# 18. Normalize NumPy values

def test_normalize_numpy_values():

    integer = preparation.normalize_value(
        np.int64(10)
    )

    floating = preparation.normalize_value(
        np.float64(10.5)
    )

    boolean = preparation.normalize_value(
        np.bool_(True)
    )

    assert type(integer) is int
    assert type(floating) is float
    assert type(boolean) is bool

    assert integer == 10
    assert floating == 10.5
    assert boolean is True


# 19. Normalize timestamps

def test_normalize_timestamp():

    timestamp = pd.Timestamp(
        "2026-12-20 10:00:00",
        tz="UTC"
    )

    result = preparation.normalize_value(timestamp)

    assert type(result) is datetime

    assert result == datetime(
        2026, 12, 20, 10, 0, 0,
        tzinfo=timezone.utc
    )


# 20. Normalize nested values

def test_normalize_nested_values():

    values = [
        np.int64(5),
        np.nan,
        np.array([1, 2]),
        ("Python", "SQL")
    ]

    result = preparation.normalize_value(values)

    assert result == [
        5,
        None,
        [1, 2],
        ["Python", "SQL"]
    ]


# 21. Prepare PostgreSQL records

def test_prepare_records(valid_df):

    valid_df.loc[0, "annual_avg_salary"] = np.nan

    records = preparation.prepare_records(valid_df)

    assert isinstance(records, list)
    assert len(records) == 3

    assert records[0]["job_id"] == "job-1"
    assert records[0]["annual_avg_salary"] is None

    assert records[0]["skills"] == [
        "Python", "SQL"
    ]


# 22. Extract unique companies

def test_extract_companies(valid_df):

    records = preparation.prepare_records(valid_df)

    companies = preparation.extract_companies(records)

    assert companies == [
        ("company-a", "Company A"),
        ("company-b", "Company B")
    ]


# 23. Extract distinct skills

def test_extract_skills(valid_df):

    records = preparation.prepare_records(valid_df)

    skills = preparation.extract_skills(records)

    assert skills == [
        "Docker",
        "Python",
        "SQL"
    ]


# 24. Extract unique job-skill relationships

def test_extract_job_skill_pairs(valid_df):

    records = preparation.prepare_records(valid_df)

    records[0]["skills"].append("Python")

    pairs = preparation.extract_job_skill_pairs(
        records
    )

    assert pairs == [
        ("job-1", "Python"),
        ("job-1", "SQL"),
        ("job-2", "Docker"),
        ("job-2", "Python"),
        ("job-3", "Python"),
        ("job-3", "SQL")
    ]


# 25. Parquet storage round trip

def test_parquet_round_trip(
    directories,
    valid_df
):

    processed_dir, _ = directories

    path = storage.save_parquet(
        valid_df,
        BATCH_ID
    )

    restored = storage.load_parquet(path)

    assert path.exists()
    assert len(restored) == len(valid_df)

    assert restored["job_id"].tolist() == (
        valid_df["job_id"].tolist()
    )

    assert restored["skills"].tolist() == (
        valid_df["skills"].tolist()
    )

    assert not list(
        processed_dir.glob("*.tmp")
    )


# 26. CSV list serialization

def test_csv_list_serialization(
    directories,
    valid_df
):

    processed_dir, _ = directories

    for column in storage.LIST_COLUMNS:

        if column not in valid_df.columns:

            valid_df[column] = [
                [] for _ in range(len(valid_df))
            ]

    path = storage.save_csv(
        valid_df,
        BATCH_ID
    )

    restored = pd.read_csv(path)

    assert len(restored) == 3

    assert json.loads(
        restored.loc[0, "skills"]
    ) == ["Python", "SQL"]

    assert json.loads(
        restored.loc[0, "categories"]
    ) == []

    assert isinstance(
        valid_df.loc[0, "skills"],
        list
    )

    assert not list(
        processed_dir.glob("*.tmp")
    )


# 27. File size calculation

def test_file_size_calculation(tmp_path):

    path = tmp_path / "sample.txt"

    path.write_bytes(b"a" * 2048)

    assert storage.get_file_size_kb(path) == 2.0

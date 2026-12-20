
import json

import pytest

from src.validation import validate_jobs


BATCH_ID = "jobs_20261220_100000_123456"


@pytest.fixture
def raw_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(
        validate_jobs,
        "RAW_DATA_DIR",
        tmp_path
    )

    return tmp_path


def write_page(directory, page, jobs, batch_id=BATCH_ID):

    path = directory / f"{batch_id}_page_{page:03d}.json"

    path.write_text(
        json.dumps({"jobs": jobs}),
        encoding="utf-8"
    )

    return path


def write_manifest(
    directory,
    pages=2,
    total_records=3,
    status="COMPLETE",
    batch_id=BATCH_ID
):

    manifest = {
        "batch_id": batch_id,
        "status": status,
        "pages_saved": pages,
        "total_records": total_records
    }

    path = directory / f"{BATCH_ID}_manifest.json"

    path.write_text(
        json.dumps(manifest),
        encoding="utf-8"
    )

    return path


def create_valid_batch(directory):

    write_page(
        directory,
        1,
        [{"guid": "job-1"}, {"guid": "job-2"}]
    )

    write_page(
        directory,
        2,
        [{"guid": "job-3"}]
    )

    write_manifest(directory)


# 1. Valid completed batch

def test_load_valid_batch(raw_dir):

    create_valid_batch(raw_dir)

    batch_id, records = validate_jobs.load_batch(BATCH_ID)

    assert batch_id == BATCH_ID
    assert len(records) == 3

    assert records[0]["record"]["guid"] == "job-1"
    assert records[2]["record"]["guid"] == "job-3"


# 2. Source provenance

def test_record_provenance(raw_dir):

    create_valid_batch(raw_dir)

    _, records = validate_jobs.load_batch(BATCH_ID)

    assert records[0]["source_file"] == (
        f"{BATCH_ID}_page_001.json"
    )

    assert records[0]["record_index"] == 0
    assert records[1]["record_index"] == 1
    assert records[2]["record_index"] == 0


# 3. Invalid batch identifiers

@pytest.mark.parametrize(
    "batch_id",
    [
        "invalid-batch",
        "../data/raw",
        "jobs_20261220",
        ""
    ]
)
def test_invalid_batch_id(raw_dir, batch_id):

    with pytest.raises(ValueError, match="Invalid batch ID"):

        validate_jobs.load_batch(batch_id)


# 4. Missing completion manifest

def test_missing_manifest(raw_dir):

    write_page(raw_dir, 1, [{"guid": "job-1"}])

    with pytest.raises(
        FileNotFoundError,
        match="Completion manifest missing"
    ):

        validate_jobs.load_batch(BATCH_ID)


# 5. Incomplete extraction

def test_incomplete_batch(raw_dir):

    create_valid_batch(raw_dir)

    write_manifest(raw_dir, status="INCOMPLETE")

    with pytest.raises(
        RuntimeError,
        match="Batch is not complete"
    ):

        validate_jobs.load_batch(BATCH_ID)


# 6. Manifest identity mismatch

def test_manifest_batch_id_mismatch(raw_dir):

    create_valid_batch(raw_dir)

    write_manifest(
        raw_dir,
        batch_id="jobs_20261219_100000_123456"
    )

    with pytest.raises(
        RuntimeError,
        match="Manifest batch ID mismatch"
    ):

        validate_jobs.load_batch(BATCH_ID)


# 7. Missing raw page

def test_missing_raw_page(raw_dir):

    write_page(raw_dir, 1, [{"guid": "job-1"}])

    write_manifest(raw_dir, pages=2)

    with pytest.raises(
        RuntimeError,
        match="Raw batch page reconciliation failed"
    ):

        validate_jobs.load_batch(BATCH_ID)


# 8. Unexpected extra page

def test_unexpected_extra_page(raw_dir):

    create_valid_batch(raw_dir)

    write_page(raw_dir, 3, [{"guid": "job-4"}])

    with pytest.raises(
        RuntimeError,
        match="Raw batch page reconciliation failed"
    ):

        validate_jobs.load_batch(BATCH_ID)


# 9. Record count mismatch

def test_record_count_mismatch(raw_dir):

    create_valid_batch(raw_dir)

    write_manifest(raw_dir, total_records=10)

    with pytest.raises(
        RuntimeError,
        match="Raw batch record count mismatch"
    ):

        validate_jobs.load_batch(BATCH_ID)


# 10. Invalid API response structure

def test_invalid_jobs_field(raw_dir):

    write_page(raw_dir, 1, {"guid": "job-1"})

    write_manifest(
        raw_dir,
        pages=1,
        total_records=1
    )

    with pytest.raises(
        ValueError,
        match="Invalid jobs field"
    ):

        validate_jobs.load_batch(BATCH_ID)


# 11. Empty batch

def test_empty_batch(raw_dir):

    write_page(raw_dir, 1, [])

    write_manifest(
        raw_dir,
        pages=1,
        total_records=0
    )

    with pytest.raises(
        ValueError,
        match="Raw batch contains no records"
    ):

        validate_jobs.load_batch(BATCH_ID)


# 12. Manifest exists but raw files do not

def test_no_raw_files(raw_dir):

    write_manifest(raw_dir)

    with pytest.raises(
        FileNotFoundError,
        match="No raw files found"
    ):

        validate_jobs.load_batch(BATCH_ID)


# 13. Backward compatibility

def test_legacy_batch_without_manifest(raw_dir):

    write_page(raw_dir, 1, [{"guid": "job-1"}])

    batch_id, records = validate_jobs.load_batch(
        BATCH_ID,
        require_manifest=False
    )

    assert batch_id == BATCH_ID
    assert len(records) == 1


# 14. Latest completed batch selection

def test_load_latest_completed_batch(raw_dir):

    create_valid_batch(raw_dir)

    older_batch = "jobs_20261219_100000_123456"

    write_page(
        raw_dir,
        1,
        [{"guid": "old-job"}],
        batch_id=older_batch
    )

    older_manifest = {
        "batch_id": older_batch,
        "status": "COMPLETE",
        "pages_saved": 1,
        "total_records": 1
    }

    path = raw_dir / f"{older_batch}_manifest.json"

    path.write_text(
        json.dumps(older_manifest),
        encoding="utf-8"
    )

    batch_id, records = validate_jobs.load_latest_batch()

    assert batch_id == BATCH_ID
    assert len(records) == 3


# 15. Latest legacy batch selection

def test_load_latest_legacy_batch(raw_dir):

    write_page(raw_dir, 1, [{"guid": "job-1"}])

    batch_id, records = validate_jobs.load_latest_batch()

    assert batch_id == BATCH_ID
    assert len(records) == 1


# 16. No available batches

def test_no_available_batches(raw_dir):

    with pytest.raises(
        FileNotFoundError,
        match="No paginated raw data files found"
    ):

        validate_jobs.load_latest_batch()


# 17. Ignore newer unfinished extraction

def test_ignore_unfinished_newer_batch(raw_dir):

    create_valid_batch(raw_dir)

    newer_batch = "jobs_20261221_100000_123456"

    write_page(
        raw_dir,
        1,
        [{"guid": "unfinished-job"}],
        batch_id=newer_batch
    )

    batch_id, records = validate_jobs.load_latest_batch()

    assert batch_id == BATCH_ID
    assert len(records) == 3

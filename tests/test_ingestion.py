
import json

from unittest.mock import Mock, MagicMock

import pytest
import requests

from src.ingestion import fetch_jobs as ingestion


BATCH_ID = "20261220_100000_123456"


@pytest.fixture
def raw_dir(tmp_path, monkeypatch):

    monkeypatch.setattr(
        ingestion,
        "RAW_DATA_DIR",
        tmp_path
    )

    return tmp_path


@pytest.fixture
def mock_session(monkeypatch):

    session = MagicMock()

    session.__enter__.return_value = session

    monkeypatch.setattr(
        ingestion,
        "create_session",
        lambda: session
    )

    monkeypatch.setattr(
        ingestion.time,
        "sleep",
        Mock()
    )

    monkeypatch.setattr(
        ingestion,
        "PAGE_SIZE",
        2
    )

    monkeypatch.setattr(
        ingestion,
        "MAX_PAGES",
        3
    )

    return session


def make_response(data):

    response = Mock()

    response.json.return_value = data

    return response


def read_manifest(directory, batch_id):

    path = directory / f"{batch_id}_manifest.json"

    return json.loads(
        path.read_text(encoding="utf-8")
    )


# 1. Retry configuration

def test_retry_configuration():

    with ingestion.create_session() as session:

        adapter = session.get_adapter(
            "https://example.com"
        )

        retry = adapter.max_retries

        assert retry.total == ingestion.MAX_RETRIES
        assert retry.backoff_factor == 2

        assert set(retry.status_forcelist) == {
            429, 500, 502, 503, 504
        }

        assert set(retry.allowed_methods) == {"GET"}

        assert retry.respect_retry_after_header


# 2. Successful API request

def test_fetch_jobs_success():

    session = Mock()

    expected = {
        "jobs": [
            {"guid": "job-1"},
            {"guid": "job-2"}
        ]
    }

    response = make_response(expected)

    session.get.return_value = response

    result = ingestion.fetch_jobs(
        session,
        offset=20
    )

    assert result == expected

    session.get.assert_called_once_with(
        ingestion.API_URL,
        params={
            "limit": ingestion.PAGE_SIZE,
            "offset": 20
        },
        timeout=ingestion.REQUEST_TIMEOUT
    )

    response.raise_for_status.assert_called_once()


# 3. Invalid API response format

@pytest.mark.parametrize(
    "data",
    [
        [],
        "invalid response",
        None
    ]
)
def test_invalid_response_format(data):

    session = Mock()

    session.get.return_value = make_response(data)

    with pytest.raises(
        ValueError,
        match="Invalid API response format"
    ):

        ingestion.fetch_jobs(session, offset=0)


# 4. Missing or invalid jobs field

@pytest.mark.parametrize(
    "data",
    [
        {},
        {"jobs": None},
        {"jobs": "invalid"},
        {"jobs": {"guid": "job-1"}}
    ]
)
def test_invalid_jobs_field(data):

    session = Mock()

    session.get.return_value = make_response(data)

    with pytest.raises(
        ValueError,
        match="Missing or invalid jobs field"
    ):

        ingestion.fetch_jobs(session, offset=0)


# 5. Empty API response

def test_fetch_empty_jobs():

    session = Mock()

    session.get.return_value = make_response(
        {"jobs": []}
    )

    result = ingestion.fetch_jobs(session, offset=0)

    assert result == {"jobs": []}


# 6. Network timeout

def test_network_timeout():

    session = Mock()

    session.get.side_effect = requests.Timeout(
        "Request timed out"
    )

    with pytest.raises(requests.Timeout):

        ingestion.fetch_jobs(session, offset=0)


# 7. HTTP error

def test_http_error():

    session = Mock()

    response = make_response({})

    response.raise_for_status.side_effect = (
        requests.HTTPError("503 Service Unavailable")
    )

    session.get.return_value = response

    with pytest.raises(requests.HTTPError):

        ingestion.fetch_jobs(session, offset=0)

    response.json.assert_not_called()


# 8. Invalid JSON

def test_invalid_json():

    session = Mock()

    response = Mock()

    response.json.side_effect = (
        requests.exceptions.JSONDecodeError(
            "Invalid JSON",
            "",
            0
        )
    )

    session.get.return_value = response

    with pytest.raises(ValueError):

        ingestion.fetch_jobs(session, offset=0)


# 9. Raw data storage

def test_save_raw_data(raw_dir):

    data = {
        "jobs": [
            {
                "guid": "job-1",
                "title": "Data Engineer"
            }
        ]
    }

    ingestion.save_raw_data(
        data,
        BATCH_ID,
        page=1
    )

    path = raw_dir / (
        f"jobs_{BATCH_ID}_page_001.json"
    )

    assert path.exists()

    saved_data = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert saved_data == data

    assert not list(raw_dir.glob("*.tmp"))


# 10. Completion manifest storage

def test_save_batch_manifest(raw_dir):

    ingestion.save_batch_manifest(
        batch_id=BATCH_ID,
        total_jobs=10,
        unique_jobs=8,
        pages_saved=2
    )

    manifest = read_manifest(
        raw_dir,
        f"jobs_{BATCH_ID}"
    )

    assert manifest["batch_id"] == f"jobs_{BATCH_ID}"
    assert manifest["status"] == "COMPLETE"
    assert manifest["total_records"] == 10
    assert manifest["unique_guids"] == 8
    assert manifest["pages_saved"] == 2

    assert manifest["completed_at"]

    assert not list(raw_dir.glob("*.tmp"))


# 11. Successful paginated extraction

def test_successful_paginated_pipeline(
    raw_dir,
    mock_session
):

    mock_session.get.side_effect = [
        make_response({
            "jobs": [
                {"guid": "job-1"},
                {"guid": "job-2"}
            ]
        }),
        make_response({
            "jobs": [
                {"guid": "job-3"},
                {"guid": "job-4"}
            ]
        }),
        make_response({
            "jobs": [
                {"guid": "job-5"}
            ]
        })
    ]

    batch_id = ingestion.run_pipeline()

    assert batch_id.startswith("jobs_")

    manifest = read_manifest(raw_dir, batch_id)

    assert manifest["status"] == "COMPLETE"
    assert manifest["total_records"] == 5
    assert manifest["unique_guids"] == 5
    assert manifest["pages_saved"] == 3

    pages = list(
        raw_dir.glob(f"{batch_id}_page_*.json")
    )

    assert len(pages) == 3

    offsets = [
        call.kwargs["params"]["offset"]
        for call in mock_session.get.call_args_list
    ]

    assert offsets == [0, 2, 4]

    assert ingestion.time.sleep.call_count == 2


# 12. Stop after a partially filled page

def test_stop_after_partial_page(
    raw_dir,
    mock_session
):

    mock_session.get.return_value = make_response({
        "jobs": [{"guid": "job-1"}]
    })

    batch_id = ingestion.run_pipeline()

    manifest = read_manifest(raw_dir, batch_id)

    assert mock_session.get.call_count == 1

    assert manifest["pages_saved"] == 1
    assert manifest["total_records"] == 1

    ingestion.time.sleep.assert_not_called()


# 13. Stop after an empty subsequent page

def test_stop_after_empty_page(
    raw_dir,
    mock_session
):

    mock_session.get.side_effect = [
        make_response({
            "jobs": [
                {"guid": "job-1"},
                {"guid": "job-2"}
            ]
        }),
        make_response({"jobs": []})
    ]

    batch_id = ingestion.run_pipeline()

    manifest = read_manifest(raw_dir, batch_id)

    assert mock_session.get.call_count == 2

    assert manifest["pages_saved"] == 1
    assert manifest["total_records"] == 2


# 14. Empty extraction must fail

def test_empty_pipeline_fails(
    raw_dir,
    mock_session
):

    mock_session.get.return_value = make_response({
        "jobs": []
    })

    with pytest.raises(
        ValueError,
        match="Ingestion produced an empty batch"
    ):

        ingestion.run_pipeline()

    assert not list(
        raw_dir.glob("*_manifest.json")
    )

    assert not list(
        raw_dir.glob("*_page_*.json")
    )


# 15. Duplicate GUID counting

def test_duplicate_guid_count(
    raw_dir,
    mock_session
):

    mock_session.get.side_effect = [
        make_response({
            "jobs": [
                {"guid": "job-1"},
                {"guid": "job-2"}
            ]
        }),
        make_response({
            "jobs": [
                {"guid": "job-1"}
            ]
        })
    ]

    batch_id = ingestion.run_pipeline()

    manifest = read_manifest(raw_dir, batch_id)

    assert manifest["total_records"] == 3
    assert manifest["unique_guids"] == 2


# 16. Missing GUIDs are excluded from unique count

def test_missing_guid_count(
    raw_dir,
    mock_session
):

    mock_session.get.side_effect = [
        make_response({
            "jobs": [
                {"guid": "job-1"},
                {"title": "Missing GUID"}
            ]
        }),
        make_response({
            "jobs": [
                {"guid": ""}
            ]
        })
    ]

    batch_id = ingestion.run_pipeline()

    manifest = read_manifest(raw_dir, batch_id)

    assert manifest["total_records"] == 3
    assert manifest["unique_guids"] == 1


# 17. Maximum page limit

def test_maximum_page_limit(
    raw_dir,
    mock_session
):

    mock_session.get.return_value = make_response({
        "jobs": [
            {"guid": "job-1"},
            {"guid": "job-2"}
        ]
    })

    batch_id = ingestion.run_pipeline()

    manifest = read_manifest(raw_dir, batch_id)

    assert mock_session.get.call_count == 3

    assert manifest["pages_saved"] == 3
    assert manifest["total_records"] == 6

    assert ingestion.time.sleep.call_count == 2


# 18. Network failure during pagination

def test_partial_extraction_failure(
    raw_dir,
    mock_session
):

    mock_session.get.side_effect = [
        make_response({
            "jobs": [
                {"guid": "job-1"},
                {"guid": "job-2"}
            ]
        }),
        requests.Timeout("Network failure")
    ]

    with pytest.raises(requests.Timeout):

        ingestion.run_pipeline()

    # The first page remains available for inspection.

    assert len(
        list(raw_dir.glob("*_page_*.json"))
    ) == 1

    # An incomplete extraction must not publish a manifest.

    assert not list(
        raw_dir.glob("*_manifest.json")
    )


# 19. Invalid response during extraction

def test_invalid_pipeline_response(
    raw_dir,
    mock_session
):

    mock_session.get.return_value = make_response({
        "unexpected_field": []
    })

    with pytest.raises(
        ValueError,
        match="Missing or invalid jobs field"
    ):

        ingestion.run_pipeline()

    assert not list(
        raw_dir.glob("*_manifest.json")
    )


# 20. Storage failure

def test_storage_failure(
    raw_dir,
    mock_session,
    monkeypatch
):

    mock_session.get.return_value = make_response({
        "jobs": [{"guid": "job-1"}]
    })

    monkeypatch.setattr(
        ingestion,
        "save_raw_data",
        Mock(side_effect=OSError("Disk write failed"))
    )

    with pytest.raises(
        OSError,
        match="Disk write failed"
    ):

        ingestion.run_pipeline()

    assert not list(
        raw_dir.glob("*_manifest.json")
    )

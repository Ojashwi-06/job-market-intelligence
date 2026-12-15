
import pandas as pd
import pytest

from src.transformation.clean_jobs import (
    clean_html,
    normalize_salary
)

from src.transformation.deduplicate_jobs import (
    deduplicate_jobs
)

from src.transformation.enrich_jobs import (
    generate_job_id,
    is_worldwide,
    is_india_eligible
)


def test_html_cleaning():

    text = "<h1>Python</h1><p>SQL</p>"

    assert clean_html(text) == "Python SQL"


def test_remove_script_tags():

    text = "<p>Python</p><script>alert(1)</script>"

    assert clean_html(text) == "Python"


def test_empty_html():

    assert clean_html("") == ""


@pytest.mark.parametrize(
    "amount, period, expected",
    [
        (100000, "annual", 100000),
        (5000, "monthly", 60000),
        (1000, "weekly", 52000),
        (200, "daily", 52000),
        (50, "hourly", 104000)
    ]
)
def test_salary_normalization(
    amount, period, expected
):

    assert normalize_salary(
        amount, period
    ) == expected


def test_missing_salary():

    assert normalize_salary(
        None, "annual"
    ) is None


def test_unknown_salary_period():

    assert normalize_salary(
        5000, "unknown"
    ) is None


def test_stable_job_id():

    guid = "job-001"

    assert generate_job_id(guid) == generate_job_id(guid)

    assert len(generate_job_id(guid)) == 64


def test_different_job_ids():

    assert generate_job_id("job-001") != (
        generate_job_id("job-002")
    )


def test_worldwide_jobs():

    assert is_worldwide([]) is True
    assert is_worldwide(["Worldwide"]) is True
    assert is_worldwide(["United States"]) is False


def test_india_eligibility():

    assert is_india_eligible(["India"]) is True
    assert is_india_eligible(["INDIA"]) is True
    assert is_india_eligible([]) is True
    assert is_india_eligible(["Germany"]) is False


def test_deduplication():

    record = {
        "guid": "job-001",
        "title": "Data Engineer",
        "company_name": "Example",
        "description": "Python and SQL",
        "employment_type": "Full Time",
        "currency": "USD",
        "min_salary": 80000,
        "max_salary": 100000,
        "published_at": pd.Timestamp(
            "2026-12-14", tz="UTC"
        ),
        "expires_at": pd.Timestamp(
            "2027-01-14", tz="UTC"
        )
    }

    incomplete = record.copy()

    incomplete["min_salary"] = None

    df = pd.DataFrame([
        incomplete,
        record
    ])

    result, removed = deduplicate_jobs(df)

    assert len(result) == 1

    assert removed == 1

    assert result.iloc[0]["min_salary"] == 80000


def test_deduplication_idempotency():

    record = {
        "guid": "job-001",
        "title": "Data Engineer",
        "company_name": "Example",
        "description": "Python",
        "employment_type": "Full Time",
        "currency": "USD",
        "min_salary": 80000,
        "max_salary": 100000,
        "published_at": pd.Timestamp(
            "2026-12-14", tz="UTC"
        ),
        "expires_at": pd.Timestamp(
            "2027-01-14", tz="UTC"
        )
    }

    df = pd.DataFrame([record, record])

    first, removed_first = deduplicate_jobs(df)

    second, removed_second = deduplicate_jobs(first)

    pd.testing.assert_frame_equal(first, second)

    assert removed_first == 1

    assert removed_second == 0

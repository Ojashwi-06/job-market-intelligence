
import pytest
from pydantic import ValidationError

from src.validation.schemas import JobSchema


def sample_job():
    return {
        "guid": "job-001",
        "title": "Data Engineer",
        "companyName": "Example Company",
        "companySlug": "example-company",
        "description": "Experience with Python and SQL.",
        "pubDate": 1797260561,
        "applicationLink": "https://example.com/jobs/001",
        "minSalary": 80000,
        "maxSalary": 120000,
        "currency": "usd"
    }


def test_valid_job():
    job = JobSchema.model_validate(sample_job())

    assert job.title == "Data Engineer"
    assert job.currency == "USD"


def test_missing_title():
    data = sample_job()
    del data["title"]

    with pytest.raises(ValidationError):
        JobSchema.model_validate(data)


def test_negative_salary():
    data = sample_job()
    data["minSalary"] = -5000

    with pytest.raises(ValidationError):
        JobSchema.model_validate(data)


def test_invalid_salary_range():
    data = sample_job()
    data["minSalary"] = 150000

    with pytest.raises(ValidationError):
        JobSchema.model_validate(data)


def test_optional_salary():
    data = sample_job()
    del data["minSalary"]
    del data["maxSalary"]

    job = JobSchema.model_validate(data)

    assert job.minSalary is None
    assert job.maxSalary is None


def test_empty_guid():
    data = sample_job()
    data["guid"] = "   "

    with pytest.raises(ValidationError):
        JobSchema.model_validate(data)


def test_invalid_timestamp():
    data = sample_job()
    data["pubDate"] = -1

    with pytest.raises(ValidationError):
        JobSchema.model_validate(data)


def test_invalid_data_type():
    data = sample_job()
    data["minSalary"] = "unknown"

    with pytest.raises(ValidationError):
        JobSchema.model_validate(data)

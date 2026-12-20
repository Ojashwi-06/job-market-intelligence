
import json

import pandas as pd
import pytest

from src.quality.quality_checks import (
    percentage,
    generate_quality_report
)

from src.quality import report as report_module


BATCH_ID = "jobs_20261220_100000_123456"


@pytest.fixture
def valid_df():

    records = []

    for i in range(10):

        records.append({
            "guid": f"guid-{i}",
            "job_id": f"job-{i}",
            "title": "Data Engineer",
            "company_name": "Test Company",
            "description": "Python and SQL required",
            "published_at": pd.Timestamp(
                "2026-12-19",
                tz="UTC"
            ),
            "application_link": (
                f"https://example.com/jobs/{i}"
            ),
            "annual_min_salary": 80000.0,
            "annual_max_salary": 120000.0,
            "salary_disclosed": True,
            "skills": ["Python", "SQL"],
            "skill_count": 2
        })

    return pd.DataFrame(records)


def build_report(
    df,
    raw_count=None,
    rejected_count=0,
    duplicates_removed=0
):

    if raw_count is None:

        raw_count = (
            len(df)
            + rejected_count
            + duplicates_removed
        )

    return generate_quality_report(
        df=df,
        batch_id=BATCH_ID,
        raw_count=raw_count,
        rejected_count=rejected_count,
        duplicates_removed=duplicates_removed
    )


def get_check(report, name):

    return next(
        check
        for check in report["checks"]
        if check["name"] == name
    )


# 1. Percentage calculation

@pytest.mark.parametrize(
    "count,total,expected",
    [
        (5, 10, 50.0),
        (1, 3, 33.33),
        (0, 10, 0.0),
        (0, 0, 0.0),
        (10, 10, 100.0)
    ]
)
def test_percentage(count, total, expected):

    assert percentage(count, total) == expected


# 2. Valid dataset

def test_valid_dataset_passes(valid_df):

    report = build_report(valid_df)

    assert report["overall_status"] == "PASS"

    assert report["summary"]["total_checks"] == 10
    assert report["summary"]["passed_checks"] == 10
    assert report["summary"]["critical_failures"] == 0
    assert report["summary"]["warnings"] == 0


# 3. Empty dataset

def test_empty_dataset_fails(valid_df):

    empty_df = valid_df.iloc[0:0].copy()

    report = build_report(empty_df)

    assert report["overall_status"] == "FAIL"

    assert get_check(
        report, "Non-empty dataset"
    )["status"] == "FAIL"

    assert report["metrics"][
        "average_skills_per_job"
    ] == 0.0

    assert report["metrics"][
        "average_posting_age_days"
    ] is None


# 4. Schema acceptance below threshold

def test_low_acceptance_rate(valid_df):

    report = build_report(
        valid_df,
        raw_count=12,
        rejected_count=2
    )

    assert report["overall_status"] == "FAIL"

    check = get_check(
        report, "Schema acceptance rate"
    )

    assert check["status"] == "FAIL"
    assert check["value"] == 83.33


# 5. Acceptance threshold boundary

def test_acceptance_threshold_boundary(valid_df):

    report = build_report(
        valid_df,
        raw_count=20,
        rejected_count=1,
        duplicates_removed=9
    )

    check = get_check(
        report, "Schema acceptance rate"
    )

    assert check["value"] == 95.0
    assert check["status"] == "PASS"
    assert report["overall_status"] == "PASS"


# 6. Duplicate GUIDs

def test_duplicate_guids_fail(valid_df):

    valid_df.loc[1, "guid"] = valid_df.loc[0, "guid"]

    report = build_report(valid_df)

    assert report["overall_status"] == "FAIL"

    assert get_check(
        report, "GUID uniqueness"
    )["status"] == "FAIL"


# 7. Duplicate job IDs

def test_duplicate_job_ids_fail(valid_df):

    valid_df.loc[1, "job_id"] = (
        valid_df.loc[0, "job_id"]
    )

    report = build_report(valid_df)

    assert report["overall_status"] == "FAIL"

    assert get_check(
        report, "Job ID uniqueness"
    )["status"] == "FAIL"


# 8. Missing essential fields

@pytest.mark.parametrize(
    "column,value",
    [
        ("title", None),
        ("company_name", ""),
        ("description", "   "),
        ("application_link", None),
        ("published_at", pd.NaT)
    ]
)
def test_missing_essential_fields(
    valid_df,
    column,
    value
):

    valid_df.loc[0, column] = value

    report = build_report(valid_df)

    assert report["overall_status"] == "FAIL"

    assert get_check(
        report, "Essential field completeness"
    )["status"] == "FAIL"

    assert report["field_completeness"][column] == 90.0


# 9. Invalid salary range

def test_invalid_salary_range(valid_df):

    valid_df.loc[0, "annual_min_salary"] = 150000.0
    valid_df.loc[0, "annual_max_salary"] = 100000.0

    report = build_report(valid_df)

    assert report["overall_status"] == "FAIL"

    check = get_check(
        report, "Salary range consistency"
    )

    assert check["status"] == "FAIL"
    assert check["value"] == 1


# 10. Missing salary bounds are permitted

def test_missing_salary_bounds(valid_df):

    valid_df.loc[0, "annual_min_salary"] = float("nan")
    valid_df.loc[1, "annual_max_salary"] = float("nan")

    report = build_report(valid_df)

    assert get_check(
        report, "Salary range consistency"
    )["status"] == "PASS"


# 11. Incorrect skill count

def test_inconsistent_skill_count(valid_df):

    valid_df.loc[0, "skill_count"] = 5

    report = build_report(valid_df)

    assert report["overall_status"] == "FAIL"

    check = get_check(
        report, "Skill count consistency"
    )

    assert check["status"] == "FAIL"
    assert check["value"] == 1


# 12. Valid record reconciliation

def test_valid_record_reconciliation(valid_df):

    report = build_report(
        valid_df,
        raw_count=20,
        rejected_count=1,
        duplicates_removed=9
    )

    assert report["record_counts"] == {
        "raw": 20,
        "accepted": 19,
        "rejected": 1,
        "duplicates_removed": 9,
        "processed": 10
    }

    assert get_check(
        report, "Record count reconciliation"
    )["status"] == "PASS"


# 13. Invalid record reconciliation

def test_invalid_record_reconciliation(valid_df):

    report = build_report(
        valid_df,
        raw_count=15,
        duplicates_removed=2
    )

    assert report["overall_status"] == "FAIL"

    check = get_check(
        report, "Record count reconciliation"
    )

    assert check["status"] == "FAIL"
    assert check["value"] == 12


# 14. Low salary disclosure warning

def test_low_salary_disclosure_warning(valid_df):

    valid_df["salary_disclosed"] = False

    report = build_report(valid_df)

    assert report["overall_status"] == "PASS_WITH_WARNINGS"

    check = get_check(report, "Salary disclosure")

    assert check["status"] == "FAIL"
    assert check["severity"] == "warning"

    assert report["summary"]["warnings"] == 1
    assert report["summary"]["critical_failures"] == 0


# 15. Low skill coverage warning

def test_low_skill_coverage_warning(valid_df):

    valid_df["skills"] = [
        [] for _ in range(len(valid_df))
    ]

    valid_df["skill_count"] = 0

    report = build_report(valid_df)

    assert report["overall_status"] == "PASS_WITH_WARNINGS"

    check = get_check(
        report, "Skill extraction coverage"
    )

    assert check["status"] == "FAIL"
    assert check["severity"] == "warning"


# 16. Warning threshold boundaries

def test_warning_threshold_boundaries(valid_df):

    valid_df["salary_disclosed"] = [
        i < 3 for i in range(10)
    ]

    valid_df["skills"] = [
        ["Python"] if i < 3 else []
        for i in range(10)
    ]

    valid_df["skill_count"] = (
        valid_df["skills"].apply(len)
    )

    report = build_report(valid_df)

    assert report["overall_status"] == "PASS"

    assert report["metrics"][
        "salary_disclosure_rate"
    ] == 30.0

    assert report["metrics"][
        "skill_extraction_coverage"
    ] == 30.0


# 17. Multiple warnings

def test_multiple_warnings(valid_df):

    valid_df["salary_disclosed"] = False

    valid_df["skills"] = [
        [] for _ in range(len(valid_df))
    ]

    valid_df["skill_count"] = 0

    report = build_report(valid_df)

    assert report["overall_status"] == "PASS_WITH_WARNINGS"
    assert report["summary"]["warnings"] == 2
    assert report["summary"]["passed_checks"] == 8


# 18. Critical failure overrides warnings

def test_critical_failure_overrides_warning(valid_df):

    valid_df["salary_disclosed"] = False
    valid_df.loc[0, "title"] = ""

    report = build_report(valid_df)

    assert report["overall_status"] == "FAIL"
    assert report["summary"]["critical_failures"] == 1
    assert report["summary"]["warnings"] == 1


# 19. Quality metrics

def test_quality_metrics(valid_df):

    report = build_report(valid_df)

    metrics = report["metrics"]

    assert metrics["acceptance_rate"] == 100.0
    assert metrics["guid_uniqueness"] == 100.0
    assert metrics["essential_field_completeness"] == 100.0
    assert metrics["salary_disclosure_rate"] == 100.0
    assert metrics["skill_extraction_coverage"] == 100.0
    assert metrics["average_skills_per_job"] == 2.0

    assert isinstance(
        metrics["average_posting_age_days"],
        float
    )


# 20. Quality report JSON storage

def test_save_quality_report(
    valid_df,
    tmp_path,
    monkeypatch
):

    monkeypatch.setattr(
        report_module,
        "QUALITY_REPORT_DIR",
        tmp_path
    )

    report = build_report(valid_df)

    path = report_module.save_quality_report(report)

    assert path.exists()

    assert path.name == f"{BATCH_ID}_quality.json"

    saved_report = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert saved_report == report

    assert not list(tmp_path.glob("*.tmp"))


# 21. Existing quality report replacement

def test_replace_quality_report(
    valid_df,
    tmp_path,
    monkeypatch
):

    monkeypatch.setattr(
        report_module,
        "QUALITY_REPORT_DIR",
        tmp_path
    )

    first_report = build_report(valid_df)

    path = report_module.save_quality_report(
        first_report
    )

    valid_df.loc[0, "title"] = ""

    second_report = build_report(valid_df)

    second_path = report_module.save_quality_report(
        second_report
    )

    assert path == second_path

    saved_report = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert saved_report["overall_status"] == "FAIL"

    assert not list(tmp_path.glob("*.tmp"))


# 22. Printed report output

def test_print_quality_report(valid_df, capsys):

    report = build_report(valid_df)

    report_module.print_quality_report(report)

    output = capsys.readouterr().out

    assert "DATA QUALITY REPORT" in output
    assert BATCH_ID in output
    assert "Overall status: PASS" in output
    assert "GUID uniqueness" in output
    assert "Salary disclosure" in output
    assert "Summary:" in output

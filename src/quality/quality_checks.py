
import pandas as pd

from datetime import datetime, timezone

from src.config import (
    MIN_ACCEPTANCE_RATE,
    MIN_SALARY_DISCLOSURE,
    MIN_SKILL_COVERAGE
)


def percentage(count, total):

    if total == 0:
        return 0.0

    return round(count / total * 100, 2)


def generate_quality_report(
    df,
    batch_id,
    raw_count,
    rejected_count,
    duplicates_removed
):

    total = len(df)

    accepted_count = raw_count - rejected_count

    acceptance_rate = percentage(
        accepted_count,
        raw_count
    )

    checks = []

    def add_check(name, passed, value,
                  threshold, severity="critical"):

        checks.append({
            "name": name,
            "status": "PASS" if passed else "FAIL",
            "value": value,
            "threshold": threshold,
            "severity": severity
        })

    # 1. Dataset availability

    add_check(
        "Non-empty dataset",
        total > 0,
        total,
        "> 0"
    )

    # 2. Schema acceptance

    add_check(
        "Schema acceptance rate",
        acceptance_rate >= MIN_ACCEPTANCE_RATE,
        acceptance_rate,
        f">= {MIN_ACCEPTANCE_RATE}%"
    )

    # 3. GUID uniqueness

    unique_guids = int(df["guid"].nunique())

    add_check(
        "GUID uniqueness",
        total > 0 and unique_guids == total,
        percentage(unique_guids, total),
        "100%"
    )

    # 4. Job ID uniqueness

    unique_ids = int(df["job_id"].nunique())

    add_check(
        "Job ID uniqueness",
        total > 0 and unique_ids == total,
        percentage(unique_ids, total),
        "100%"
    )

    # 5. Essential field completeness

    required_columns = [
        "guid",
        "job_id",
        "title",
        "company_name",
        "description",
        "published_at",
        "application_link"
    ]

    completeness = {}

    for column in required_columns:

        present = (
            df[column].notna()
            & df[column].astype("string")
                .str.strip().ne("").fillna(False)
        )

        completeness[column] = percentage(
            int(present.sum()),
            total
        )

    overall_completeness = round(
        sum(completeness.values())
        / len(required_columns),
        2
    )

    add_check(
        "Essential field completeness",
        total > 0 and all(
            value == 100
            for value in completeness.values()
        ),
        overall_completeness,
        "100%"
    )

    # 6. Salary range consistency

    both_present = (
        df["annual_min_salary"].notna()
        & df["annual_max_salary"].notna()
    )

    invalid_salary = int((
        both_present
        & (
            df["annual_min_salary"]
            > df["annual_max_salary"]
        )
    ).sum())

    add_check(
        "Salary range consistency",
        invalid_salary == 0,
        invalid_salary,
        "0 invalid ranges"
    )

    # 7. Skill count consistency

    inconsistent_skills = int((
        df["skill_count"]
        != df["skills"].apply(len)
    ).sum())

    add_check(
        "Skill count consistency",
        inconsistent_skills == 0,
        inconsistent_skills,
        "0 inconsistent records"
    )

    # 8. Record count reconciliation

    accounted_records = (
        total
        + rejected_count
        + duplicates_removed
    )

    add_check(
        "Record count reconciliation",
        accounted_records == raw_count,
        accounted_records,
        f"{raw_count} records"
    )

    # 9. Salary disclosure

    salary_disclosure = percentage(
        int(df["salary_disclosed"].sum()),
        total
    )

    add_check(
        "Salary disclosure",
        salary_disclosure >= MIN_SALARY_DISCLOSURE,
        salary_disclosure,
        f">= {MIN_SALARY_DISCLOSURE}%",
        severity="warning"
    )

    # 10. Skill extraction coverage

    skill_coverage = percentage(
        int((df["skill_count"] > 0).sum()),
        total
    )

    add_check(
        "Skill extraction coverage",
        skill_coverage >= MIN_SKILL_COVERAGE,
        skill_coverage,
        f">= {MIN_SKILL_COVERAGE}%",
        severity="warning"
    )

    # Timeliness statistics

    now = pd.Timestamp.now(tz="UTC")

    posting_age = (
        now - df["published_at"]
    ).dt.total_seconds() / 86400

    valid_ages = posting_age.dropna()

    average_age = (
        round(float(valid_ages.mean()), 2)
        if not valid_ages.empty
        else None
    )

    # Determine overall pipeline status

    critical_failures = [
        check for check in checks
        if check["status"] == "FAIL"
        and check["severity"] == "critical"
    ]

    warnings = [
        check for check in checks
        if check["status"] == "FAIL"
        and check["severity"] == "warning"
    ]

    if critical_failures:
        overall_status = "FAIL"

    elif warnings:
        overall_status = "PASS_WITH_WARNINGS"

    else:
        overall_status = "PASS"

    passed_checks = sum(
        check["status"] == "PASS"
        for check in checks
    )

    return {
        "batch_id": batch_id,
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "overall_status": overall_status,

        "record_counts": {
            "raw": raw_count,
            "accepted": accepted_count,
            "rejected": rejected_count,
            "duplicates_removed": duplicates_removed,
            "processed": total
        },

        "metrics": {
            "acceptance_rate": acceptance_rate,
            "guid_uniqueness": percentage(
                unique_guids, total
            ),
            "essential_field_completeness":
                overall_completeness,
            "salary_disclosure_rate":
                salary_disclosure,
            "skill_extraction_coverage":
                skill_coverage,
            "average_skills_per_job": (
                round(float(df["skill_count"].mean()), 2)
                if total else 0.0
            ),
            "average_posting_age_days": average_age
        },

        "field_completeness": completeness,

        "summary": {
            "total_checks": len(checks),
            "passed_checks": passed_checks,
            "critical_failures": len(critical_failures),
            "warnings": len(warnings),
            "check_pass_rate": percentage(
                passed_checks,
                len(checks)
            )
        },

        "checks": checks
    }

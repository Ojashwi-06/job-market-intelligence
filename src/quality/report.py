
import json

from src.config import QUALITY_REPORT_DIR

from src.validation.validate_jobs import (
    load_latest_batch,
    validate_records
)

from src.transformation.clean_jobs import clean_jobs

from src.transformation.deduplicate_jobs import (
    deduplicate_jobs
)

from src.transformation.enrich_jobs import enrich_jobs

from src.transformation.extract_skills import (
    enrich_with_skills
)

from src.quality.quality_checks import (
    generate_quality_report
)


def save_quality_report(report):

    QUALITY_REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path = (
        QUALITY_REPORT_DIR
        / f"{report['batch_id']}_quality.json"
    )

    temp_path = file_path.with_suffix(".tmp")

    with open(
        temp_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False
        )

    temp_path.replace(file_path)

    return file_path


def print_quality_report(report):

    print("\n" + "=" * 65)
    print("DATA QUALITY REPORT")
    print("=" * 65)

    print("Batch:", report["batch_id"])

    print(
        "Overall status:",
        report["overall_status"]
    )

    print("\nRecord counts:")

    for key, value in report["record_counts"].items():
        print(f"{key:<30} {value}")

    print("\nQuality checks:")

    for check in report["checks"]:

        print(
            f"[{check['status']}] "
            f"{check['name']:<35} "
            f"{check['value']}"
        )

    print("\nQuality metrics:")

    for key, value in report["metrics"].items():
        print(f"{key:<35} {value}")

    print("\nSummary:")

    for key, value in report["summary"].items():
        print(f"{key:<30} {value}")

    print("=" * 65)


def main():

    batch_id, records = load_latest_batch()

    accepted, rejected, errors = validate_records(
        records
    )

    df = clean_jobs(accepted)

    df, removed = deduplicate_jobs(df)

    df = enrich_jobs(df)

    df = enrich_with_skills(df)

    report = generate_quality_report(
        df=df,
        batch_id=batch_id,
        raw_count=len(records),
        rejected_count=len(rejected),
        duplicates_removed=removed
    )

    file_path = save_quality_report(report)

    print_quality_report(report)

    print("\nReport saved to:")
    print(file_path)

    if report["overall_status"] == "FAIL":

        raise RuntimeError(
            "Critical data quality checks failed."
        )


if __name__ == "__main__":
    main()

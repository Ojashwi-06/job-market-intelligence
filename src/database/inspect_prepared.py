from src.database.prepare_data import (
    load_latest_processed_batch,
    parse_batch_timestamp,
    prepare_records,
    extract_companies,
    extract_skills,
    extract_job_skill_pairs,
)


def inspect_prepared_data():

    batch_id, df, report = (
        load_latest_processed_batch()
    )

    records = prepare_records(df)

    companies = extract_companies(records)

    skills = extract_skills(records)

    job_skill_pairs = (
        extract_job_skill_pairs(records)
    )

    print("\n===== BATCH INFORMATION =====")

    print("Batch ID:", batch_id)

    print(
        "Ingestion timestamp:",
        parse_batch_timestamp(batch_id),
    )

    print(
        "Quality status:",
        report["overall_status"],
    )

    print("\n===== ENTITY COUNTS =====")

    print("Jobs:", len(records))
    print("Companies:", len(companies))
    print("Skills:", len(skills))

    print(
        "Job-skill relationships:",
        len(job_skill_pairs),
    )

    print(
        "Job-batch relationships:",
        len(records),
    )

    print("\n===== SAMPLE COMPANIES =====")

    for company in companies[:5]:
        print(company)

    print("\n===== SAMPLE SKILLS =====")

    print(skills[:15])

    print("\n===== DATA TYPE VERIFICATION =====")

    sample = records[0]

    fields = [
        "job_id",
        "title",
        "min_salary",
        "annual_avg_salary",
        "published_at",
        "expires_at",
        "skills",
        "india_eligible",
        "location_restrictions",
    ]

    for field in fields:

        value = sample[field]

        print(
            f"{field}: "
            f"{type(value).__name__} "
            f"| {str(value)[:100]}"
        )

    print("\n===== INTEGRITY CHECKS =====")

    assert len(records) == len({
        record["job_id"]
        for record in records
    })

    assert len(companies) == len({
        company[0]
        for company in companies
    })

    assert len(skills) == len(set(skills))

    assert len(job_skill_pairs) == sum(
        len(record["skills"])
        for record in records
    )

    print("All preparation checks passed.")


if __name__ == "__main__":
    inspect_prepared_data()
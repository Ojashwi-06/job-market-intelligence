
from collections import Counter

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


def main():

    batch_id, records = load_latest_batch()

    accepted, rejected, errors = validate_records(
        records
    )

    df = clean_jobs(accepted)

    df, removed = deduplicate_jobs(df)

    df = enrich_jobs(df)

    df = enrich_with_skills(df)

    print("\nBatch:", batch_id)

    print("\nFinal dataset shape:")
    print(df.shape)

    jobs_with_skills = (
        df["skill_count"] > 0
    ).sum()

    print("\nSkill extraction summary:")

    print("Total jobs:", len(df))

    print("Jobs with detected skills:", jobs_with_skills)

    print(
        "Jobs without detected skills:",
        len(df) - jobs_with_skills
    )

    print(
        "Extraction coverage:",
        f"{jobs_with_skills / len(df) * 100:.2f}%"
    )

    print(
        "Average skills per job:",
        round(df["skill_count"].mean(), 2)
    )

    skill_counts = Counter(
        skill
        for skills in df["skills"]
        for skill in skills
    )

    print("\nTotal unique skills:", len(skill_counts))

    print("\nTop 15 detected skills:")

    for skill, count in skill_counts.most_common(15):

        print(f"{skill:<25} {count}")

    category_counts = Counter(
        category
        for categories in df["skill_categories"]
        for category in categories
    )

    print("\nSkill category distribution:")

    for category, count in category_counts.most_common():

        print(f"{category:<25} {count}")

    print("\nTop 5 jobs by detected skill count:")

    columns = [
        "title",
        "company_name",
        "skills",
        "skill_count"
    ]

    print(
        df.nlargest(5, "skill_count")[columns]
        .to_string(index=False)
    )

    india_df = df[df["india_eligible"]]

    india_skills = Counter(
        skill
        for skills in india_df["skills"]
        for skill in skills
    )

    print("\nTop skills in potential India-eligible jobs:")

    for skill, count in india_skills.most_common(10):

        print(f"{skill:<25} {count}")

    assert df["guid"].is_unique

    assert df["skill_count"].eq(
        df["skills"].apply(len)
    ).all()

    print("\nAll skill integrity checks passed.")


if __name__ == "__main__":
    main()

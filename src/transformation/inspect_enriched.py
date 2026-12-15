
import pandas as pd

from src.validation.validate_jobs import (
    load_latest_batch,
    validate_records
)

from src.transformation.clean_jobs import clean_jobs

from src.transformation.deduplicate_jobs import (
    deduplicate_jobs
)

from src.transformation.enrich_jobs import (
    enrich_jobs
)


def main():

    batch_id, records = load_latest_batch()

    accepted, rejected, errors = validate_records(
        records
    )

    cleaned_df = clean_jobs(accepted)

    unique_df, removed = deduplicate_jobs(
        cleaned_df
    )

    final_df = enrich_jobs(unique_df)

    print("\nBatch:", batch_id)

    print("\nDeduplication results:")
    print("Before:", len(cleaned_df))
    print("Duplicates removed:", removed)
    print("After:", len(final_df))

    print("\nFinal dataset shape:")
    print(final_df.shape)

    print("\nUnique job IDs:")
    print(final_df["job_id"].nunique())

    print("\nWorldwide jobs:")
    print(final_df["is_worldwide"].value_counts())

    print("\nPotential India-eligible jobs:")
    print(final_df["india_eligible"].value_counts())

    print("\nMonthly job distribution:")
    print(final_df["published_month"].value_counts())

    print("\nSample enriched records:")

    columns = [
        "title",
        "company_name",
        "published_date",
        "is_worldwide",
        "india_eligible"
    ]

    print(
        final_df[columns]
        .head(10)
        .to_string(index=False)
    )

    # Verify uniqueness
    assert final_df["guid"].is_unique
    assert final_df["job_id"].is_unique

    # Verify transformation repeatability
    repeated_df, repeated_removed = (
        deduplicate_jobs(unique_df)
    )

    repeated_df = enrich_jobs(repeated_df)

    pd.testing.assert_frame_equal(
        final_df,
        repeated_df
    )

    assert repeated_removed == 0

    print("\nAll integrity checks passed.")


if __name__ == "__main__":
    main()


import pandas as pd


def deduplicate_jobs(df):

    df = df.copy()

    initial_count = len(df)

    # Fields used to measure record completeness
    quality_columns = [
        "title",
        "company_name",
        "description",
        "employment_type",
        "currency",
        "min_salary",
        "max_salary",
        "published_at",
        "expires_at"
    ]

    # Count populated fields for each record
    df["_completeness_score"] = (
        df[quality_columns]
        .notna()
        .sum(axis=1)
    )

    # Preserve original input order
    df["_source_order"] = range(len(df))

    # Prioritize more complete records
    df = df.sort_values(
        by=[
            "_completeness_score",
            "published_at",
            "_source_order"
        ],
        ascending=[False, False, True]
    )

    # Retain one record per GUID
    df = df.drop_duplicates(
        subset=["guid"],
        keep="first"
    )

    # Restore original order
    df = df.sort_values("_source_order")

    # Remove temporary helper columns
    df = df.drop(
        columns=[
            "_completeness_score",
            "_source_order"
        ]
    )

    df = df.reset_index(drop=True)

    duplicates_removed = initial_count - len(df)

    return df, duplicates_removed

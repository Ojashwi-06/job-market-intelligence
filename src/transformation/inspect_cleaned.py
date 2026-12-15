
from src.validation.validate_jobs import (
    load_latest_batch,
    validate_records
)

from src.transformation.clean_jobs import clean_jobs


def main():

    batch_id, records = load_latest_batch()

    accepted, rejected, errors = validate_records(
        records
    )

    df = clean_jobs(accepted)

    print("\nBatch:", batch_id)

    print("\nDataset shape:")
    print(df.shape)

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    print("\nSample cleaned records:")

    columns = [
        "title",
        "company_name",
        "currency",
        "annual_min_salary",
        "annual_max_salary",
        "annual_avg_salary"
    ]

    print(df[columns].head().to_string(index=False))

    print("\nMissing values:")
    print(df.isna().sum())

    print("\nSalary disclosure:")
    print(df["salary_disclosed"].value_counts())

    print("\nSalary periods:")
    print(
        df["salary_period"].value_counts(
            dropna=False
        )
    )

    print("\nCurrencies:")
    print(
        df["currency"].value_counts(
            dropna=False
        )
    )

    print("\nCleaned description:")
    print(df.iloc[0]["description"][:500])

    print("\nDuplicate records:")
    print(df.duplicated(subset=["guid"]).sum())


if __name__ == "__main__":
    main()


import json
import pandas as pd
import pyarrow.parquet as pq

from src.config import PROCESSED_DATA_DIR


LIST_COLUMNS = [
    "seniority",
    "location_restrictions",
    "timezone_restrictions",
    "categories",
    "parent_categories",
    "skills",
    "skill_categories"
]


def save_csv(df, batch_id):

    PROCESSED_DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path = (
        PROCESSED_DATA_DIR
        / f"{batch_id}_processed.csv"
    )

    temp_path = file_path.with_suffix(".csv.tmp")

    csv_df = df.copy()

    # Serialize nested lists as JSON strings
    for column in LIST_COLUMNS:

        csv_df[column] = csv_df[column].apply(
            lambda values: json.dumps(
                list(values),
                ensure_ascii=False
            )
        )

    csv_df.to_csv(
        temp_path,
        index=False,
        encoding="utf-8"
    )

    temp_path.replace(file_path)

    return file_path


def save_parquet(df, batch_id):

    PROCESSED_DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path = (
        PROCESSED_DATA_DIR
        / f"{batch_id}_processed.parquet"
    )

    temp_path = file_path.with_suffix(
        ".parquet.tmp"
    )

    df.to_parquet(
        temp_path,
        engine="pyarrow",
        compression="snappy",
        index=False
    )

    temp_path.replace(file_path)

    return file_path


def get_file_size_kb(file_path):

    return round(
        file_path.stat().st_size / 1024,
        2
    )

def load_parquet(file_path):

    table = pq.read_table(file_path)

    df = table.to_pandas(
        ignore_metadata=True
    )

    # Restore nested columns as Python lists
    for column in LIST_COLUMNS:

        if column in df.columns:

            df[column] = df[column].apply(
                lambda values: (
                    list(values)
                    if values is not None
                    else []
                )
            )

    return df

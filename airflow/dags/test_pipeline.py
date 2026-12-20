import pendulum
from airflow.sdk import dag, task


@dag(
    dag_id="test_pipeline",
    description="Verify Airflow task execution",
    start_date=pendulum.datetime(
        2026, 12, 18, tz="UTC"
    ),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    tags=["test", "job-market"],
)
def test_pipeline():

    @task
    def extract():
        records = 100
        print(f"Extracted {records} records")
        return records

    @task
    def transform(records: int):
        duplicates = 7
        processed = records - duplicates

        print(f"Duplicates removed: {duplicates}")
        print(f"Processed records: {processed}")

        return processed

    @task
    def load(records: int):
        print(f"Successfully processed {records} records")

    raw_records = extract()
    processed_records = transform(raw_records)
    load(processed_records)


test_pipeline()
# Job Market Intelligence Pipeline

An automated data engineering pipeline for collecting, processing, and analysing global remote job market data.

## Project Overview

The project aims to build an end-to-end ETL pipeline that transforms raw job listings into structured, analytics-ready datasets for understanding hiring trends, salary distributions, geographic eligibility, and technical skill demand.

## Current Features

- REST API-based data ingestion using the Himalayas Jobs API
- Automated offset-based pagination
- Configurable ingestion parameters
- HTTP retry mechanism with exponential backoff
- Structured execution logging
- Timestamp-based batch identification
- Atomic raw JSON file storage
- Basic response validation
- Unique job identifier tracking

## Technology Stack

Python, REST APIs, Requests, Git

## Run the Ingestion Pipeline

Install dependencies:

`pip install -r requirements.txt`

Execute the pipeline:

`python -m src.ingestion.fetch_jobs`

## Development Status

The data ingestion layer is implemented. Data transformation, validation, PostgreSQL integration, orchestration, and analytics are planned for subsequent development stages.
## Initial Ingestion Results

The initial paginated ingestion batch successfully retrieved 100 job records across five API requests in approximately 10.29 seconds.

| Metric | Result |
|---|---:|
| Total records | 100 |
| Unique job identifiers | 93 |
| Duplicate records | 7 |
| Missing identifiers | 0 |
| Duplication rate | 7% |
| Identifier completeness | 100% |

Duplicate records are intentionally preserved in the raw data layer to maintain traceability. Deduplication and data quality validation will be performed during the transformation stage.


## Data Transformation and Quality Management — Silver Layer

The transformation pipeline converts raw job listings into validated, structured and analytics-ready datasets.

### Transformation Features

- Strict schema validation using Pydantic.
- Rejected record isolation with validation error details.
- HTML removal and text normalization using BeautifulSoup.
- Salary annualization across different payment periods.
- UTC timestamp conversion and standardized column naming.
- GUID-based deduplication using record completeness and publication date.
- Deterministic SHA-256 job identifiers.
- Geographic eligibility indicators.
- Rule-based technical skill extraction using regular expressions.
- Automated data quality checks with critical and warning thresholds.
- CSV and compressed Parquet storage.
- Export verification and structured execution logging.

### Pipeline Execution

```bash
python -m src.transformation.transform_jobs
```

### Data Quality Results

| Metric | Result |
|---|---:|
| Raw records | 100 |
| Validated records | 100 |
| Rejected records | 0 |
| Duplicates removed | 7 |
| Unique processed records | 93 |
| Processed columns | 30 |
| Distinct skills detected | 51 |
| Skill extraction coverage | 44.09% |
| Salary disclosure rate | 45.16% |
| Essential field completeness | 100% |
| Quality checks passed | 10/10 |

Results are based on the initial ingestion batch and may vary across subsequent executions.

### Storage Benchmark

| Format | File size |
|---|---:|
| CSV | 559.88 KB |
| Parquet (Snappy compression) | 316.04 KB |

Parquet reduced storage requirements by approximately 43.55% compared with CSV for the initial dataset.

### Testing

```bash
python -m pytest tests/ -v
```

The project currently contains 34 passing automated tests covering schema validation, skill extraction, data cleaning, salary normalization, deduplication, geographic enrichment and Parquet round-trip compatibility.

### Technical Challenges

A Pandas–PyArrow compatibility issue was encountered when reconstructing nested Arrow list data types during Parquet deserialization.

The issue was resolved by implementing a custom Parquet reader that bypasses Pandas-specific metadata reconstruction while preserving nested list values. A regression test was added to prevent recurrence.

### Current Limitations

- Skill extraction detects technology mentions rather than verified job requirements.
- Salary values are annualized but not converted into a common currency.
- Geographic eligibility indicators are preliminary and do not guarantee applicant eligibility.
- Historical trend analysis requires additional ingestion batches.
- Data quality checks establish structural validity rather than independently verified factual accuracy.

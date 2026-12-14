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
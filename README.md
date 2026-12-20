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

## PostgreSQL Storage and Incremental Loading

The pipeline loads validated and transformed job listings into a normalized PostgreSQL database consisting of six relational tables:

- `companies` — unique company information.
- `jobs` — processed job listings and associated metadata.
- `skills` — distinct technical skills.
- `job_skills` — many-to-many relationships between jobs and skills.
- `ingestion_batches` — ingestion metadata and data quality statistics.
- `job_batches` — historical job membership across ingestion batches.

### Database Features

- Parameterized SQL queries using Psycopg 3.
- Batch insertion using `executemany()`.
- Incremental loading using PostgreSQL UPSERT operations.
- Idempotent batch processing.
- Stable SHA-256 job identifiers.
- First-seen and last-seen timestamp tracking.
- Transaction-based loading with automatic rollback.
- Primary key, foreign key, unique and check constraints.
- B-tree, composite, partial and GIN indexes.

### Pipeline Execution

```bash
python -m src.ingestion.fetch_jobs
python -m src.transformation.transform_jobs
python -m src.database.incremental_load
```

### Current Dataset Statistics

| Metric | Value |
|---|---:|
| Ingestion batches | 2 |
| Raw records collected | 200 |
| Accepted records | 200 |
| Rejected records | 0 |
| Duplicate records removed | 11 |
| Unique job listings | 189 |
| Unique companies | 157 |
| Unique technical skills | 57 |
| Job-skill relationships | 304 |
| Job-batch relationships | 189 |
| Total database rows | 898 |
| Schema acceptance rate | 100% |

### Database Configuration

Database credentials are managed through environment variables. Copy `.env.example` to `.env` and configure the local PostgreSQL credentials.

Initialize the database tables using `sql/schema.sql` and create the analytical indexes using `sql/indexes.sql`.

### Testing

Run the standard test suite:

```bash
python -m pytest tests/ -v
```

To enable PostgreSQL integration tests in PowerShell:

```powershell
$env:RUN_DB_TESTS = "1"
python -m pytest tests/ -v
```

Integration tests require a configured, populated development database.

### Current Limitations

- Data is currently collected from a single remote-job API.
- Skill extraction is based on predefined regular expression patterns.
- Salary values are normalized by pay period but not converted across currencies.
- Geographic eligibility is inferred from API location restrictions.
- Batch membership is preserved, but complete historical versions of job attributes are not stored.
- Previously unseen out-of-order batches are rejected.
- Index performance has not yet been benchmarked on a large dataset.


## Gold Layer — SQL Analytics

The analytical layer uses PostgreSQL views and materialized views to provide reusable datasets for reporting and visualization.

### Features

- Exploratory job market analysis
- Technical skill demand and co-occurrence analysis
- Company-level hiring intelligence
- Currency-specific salary statistics and percentile analysis
- IQR-based salary outlier detection
- Window functions and rolling publication trends
- Pipeline monitoring and batch reconciliation
- Seven analytical views and two materialized views
- Concurrent materialized view refreshes
- Automated analytical integrity tests

### Current Dataset

| Metric | Value |
|---|---:|
| Ingestion batches | 2 |
| Raw records | 200 |
| Duplicate records removed | 11 |
| Unique jobs | 189 |
| Companies | 157 |
| Distinct detected skills | 57 |
| Job-skill relationships | 304 |
| India-eligible jobs | 16 |
| Salary disclosure rate | 47.09% |

### Refresh and Validation

```bash
python -m src.database.refresh_analytics
python -m pytest tests/test_analytics.py -v
```

### Limitations

The dataset represents a limited sample of remote job listings. Skill extraction and geographic eligibility use rule-based heuristics. Salary statistics are grouped by currency and should not be interpreted as comprehensive market estimates. Publication trends reflect collected listings rather than complete market activity.

## Workflow Orchestration — Apache Airflow

The ETL pipeline is orchestrated using Apache Airflow 3.1.0 in a Docker-based environment.

### Automated Workflow

1. Extract job listings from the Himalayas API.
2. Validate, clean, deduplicate and enrich raw records.
3. Verify processed datasets against data quality requirements.
4. Incrementally load records into PostgreSQL.
5. Refresh analytical materialized views.
6. Perform final database and analytics reconciliation.

### Reliability Features

- Daily execution at 9:30 AM IST.
- Batch-specific execution using XCom.
- Raw batch completion manifests.
- Data quality gates.
- Task-level retries and execution timeouts.
- Transactional database loading.
- Duplicate batch prevention.
- Protection against overlapping DAG runs.
- Centralized task logging and monitoring.
- Custom Docker image with project dependencies.

### Verified Results

- 289 unique job listings stored in PostgreSQL.
- 100 processed records in the latest scheduled batch.
- All six Airflow tasks executed successfully.
- Latest batch passed data quality checks.
- Manual and scheduled DAG execution verified.

The pipeline currently operates in a local Docker environment with PostgreSQL running on the host machine.

## Interactive Analytics Dashboard

The project includes a six-page Streamlit dashboard connected to PostgreSQL analytical and materialized views. It provides interactive visualizations, job exploration and pipeline monitoring.

| Page | Features |
|---|---|
| Market Overview | Job publication trends, employment distribution, regional eligibility and skill demand |
| Skill Demand | Technical skill rankings, regional comparisons, skill combinations and data engineering skills |
| Salary Analytics | Currency-specific salary distributions, quartiles, correlation analysis and salary transparency |
| Company Intelligence | Company rankings, skill diversity, hiring activity and individual company profiles |
| Job Explorer | Keyword search, multi-skill filtering, location and salary filters, application links and CSV exports |
| Pipeline Health | Batch monitoring, record reconciliation, data quality checks and processing trends |

### Dashboard Architecture

The dashboard uses a modular Python structure that separates database access, visualization components and individual analytical pages.

- Streamlit for the interactive interface
- Plotly for interactive visualizations
- Pandas for data manipulation and filtering
- PostgreSQL views for analytical queries
- Five-minute query caching to reduce repeated database requests

### Running the Dashboard

Ensure PostgreSQL is running and the database credentials are configured in the project environment file.

```bash
pip install -r requirements.txt
python -m streamlit run dashboard/app.py
```

Open `http://localhost:8501` in your browser.

### Dashboard Preview

![Market Overview](docs/screenshots/market_overview.png)

![Skill Demand](docs/screenshots/skill-demand.png)

![Pipeline Health](docs/screenshots/pipeline-quality.png)

### Analytical Limitations

- Results represent collected job listings rather than the entire employment market.
- Technical skills and location eligibility are identified using rule-based methods.
- Salaries are annualized without currency conversion.
- Cumulative processed records may include jobs observed in multiple batches.
- Pipeline monitoring reflects registered database batches. Live execution failures and retries are available through Apache Airflow.
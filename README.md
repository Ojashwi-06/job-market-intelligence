
# Job Market Intelligence Pipeline

An end-to-end data engineering project that automates the collection, transformation, storage and analysis of global remote job listings.

The pipeline converts raw API responses into structured, analytics-ready datasets using Python, PostgreSQL and Apache Airflow. An interactive Streamlit dashboard provides insights into technical skill demand, salary distributions, company hiring activity and pipeline performance.

## Project Highlights

| Metric | Result |
|---|---:|
| Automated tests passed | 167 |
| Unique job listings collected* | 289 |
| Companies identified* | 246 |
| Relational database tables | 6 |
| SQL analytical views | 7 |
| Materialized views | 2 |
| Skill extraction patterns | 77 |
| Airflow DAG tasks | 6 |
| Interactive dashboard pages | 6 |

*Dataset statistics represent the development snapshot on December 20, 2026. These values change with subsequent pipeline executions.

## Dashboard Preview

### Market Overview

![Market Overview](docs/screenshots/market_overview.png)

### Technical Skill Demand

![Skill Demand](docs/screenshots/skill-demand.png)

### Pipeline Monitoring

![Pipeline Health](docs/screenshots/pipeline-health.png)

Additional dashboard previews:

- [Regional Skill Comparison](docs/screenshots/skill-demand-2.png)
- [Salary Analytics](docs/screenshots/salary-analytics.png)
- [Company Intelligence](docs/screenshots/company-intelligence.png)
- [Job Explorer](docs/screenshots/job-explorer.png)
- [Data Quality Monitoring](docs/screenshots/pipeline-quality.png)

## System Architecture

```mermaid
flowchart TD

    A["Himalayas Jobs API"]

    subgraph ETL["Apache Airflow - Docker Compose"]

        B["Extract Jobs"]
        C[("Bronze - Raw JSON")]
        D["Validate, Clean and Enrich"]
        E[("Silver - Parquet and CSV")]
        F{"Data Quality Gate"}
        G["Incremental Load"]
        H["Refresh Analytical Views"]
        I["Validate Pipeline"]
        X["Block Loading and Log Failure"]

        B --> C --> D --> E --> F
        F -->|Approved| G
        F -->|Failed| X
        H --> I

    end

    A --> B

    G --> J[("PostgreSQL Warehouse")]
    J --> H
    H --> K[("Gold - Analytical Views")]
    K --> L["Streamlit and Plotly Dashboard"]

    classDef source fill:#E8F0F8,stroke:#7196BA,color:#243447
    classDef bronze fill:#F7E9D9,stroke:#C79B6B,color:#493725
    classDef silver fill:#EEE8F6,stroke:#B2A0CC,color:#40344F
    classDef gold fill:#E1F0E9,stroke:#82B5A5,color:#284A3E
    classDef failure fill:#F8E3E3,stroke:#D68E8E,color:#633333
    classDef process fill:#F5F6F8,stroke:#A2A9B3,color:#293241

    class A,J source
    class C bronze
    class E silver
    class K,L gold
    class X failure
    class B,D,F,G,H,I process
```

- [Detailed System Architecture](docs/architecture.md)
- [Database Schema and ER Diagram](docs/database_schema.md)

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Pipeline development and data processing |
| Requests | REST API ingestion |
| Pandas and NumPy | Data cleaning and transformation |
| Pydantic | Schema validation |
| BeautifulSoup | HTML cleaning |
| Apache Parquet and PyArrow | Compressed columnar storage |
| PostgreSQL 17 | Relational storage and SQL analytics |
| Psycopg 3 | PostgreSQL integration |
| Apache Airflow 3.1 | Workflow orchestration |
| Docker and Docker Compose | Airflow execution environment |
| Streamlit | Interactive analytics dashboard |
| Plotly | Data visualization |
| Pytest | Automated testing |
| Git | Version control |

## Data Pipeline

### 1. Data Ingestion — Bronze Layer

Job listings are collected from the Himalayas Jobs API using configurable offset-based pagination.

The ingestion layer implements:

- HTTP retries with exponential backoff.
- Request timeouts and rate control.
- Timestamp-based batch identification.
- Atomic JSON file storage.
- Raw response preservation.
- Batch completion manifests.
- Structured execution logging.

Raw records are preserved before transformation to maintain traceability.

### 2. Data Transformation — Silver Layer

Raw API responses are converted into structured datasets through a modular transformation pipeline.

Processing includes:

- Schema validation using Pydantic.
- Isolation of rejected records with validation errors.
- HTML removal and text normalization.
- Standardized UTC timestamps.
- Salary annualization across different payment periods.
- GUID-based deduplication.
- Deterministic SHA-256 job identifiers.
- Geographic eligibility indicators.
- Rule-based extraction of 77 technical skills.
- CSV and compressed Parquet exports.

The deduplication process prioritizes record completeness and publication date when selecting records with matching identifiers.

### 3. Data Quality Management

Each processed batch is evaluated against automated quality checks before database loading.

| Quality Check | Requirement |
|---|---|
| Dataset completeness | Non-empty dataset |
| Schema acceptance | At least 95% |
| GUID uniqueness | 100% |
| Job ID uniqueness | 100% |
| Essential field completeness | 100% |
| Salary consistency | Minimum salary does not exceed maximum |
| Skill count consistency | Extracted skills match recorded counts |
| Record reconciliation | Raw, accepted, rejected and processed counts reconcile |
| Salary disclosure | Warning below 30% |
| Skill extraction coverage | Warning below 30% |

Each batch receives one of three quality statuses:

- `PASS`
- `PASS_WITH_WARNINGS`
- `FAIL`

Failed batches are blocked from database loading. Quality reports and rejected records are retained for inspection.

### 4. PostgreSQL Storage

Processed records are loaded into a relational PostgreSQL warehouse using parameterized SQL queries and transactional UPSERT operations.

The database consists of six tables:

| Table | Responsibility |
|---|---|
| `companies` | Unique company information |
| `jobs` | Processed job listings |
| `skills` | Distinct technical skills |
| `job_skills` | Job-to-skill relationships |
| `ingestion_batches` | Batch metadata and quality statistics |
| `job_batches` | Job membership across ingestion batches |

Database features include:

- Primary key, foreign key, unique and check constraints.
- Incremental loading and duplicate prevention.
- Idempotent batch processing.
- First-seen and last-seen timestamps.
- Transaction rollback on failure.
- B-tree, composite, partial and GIN indexes.
- Advisory locking to protect concurrent loading.

Previously processed batches are skipped to prevent repeated loading.

### 5. SQL Analytics — Gold Layer

The analytical layer provides reusable SQL datasets for dashboard queries and market analysis.

#### Analytical Views

| View | Purpose |
|---|---|
| `vw_market_overview` | Overall market statistics |
| `vw_skill_demand` | Technical skill demand |
| `vw_salary_statistics` | Currency-specific salary analysis |
| `vw_company_intelligence` | Company-level hiring insights |
| `vw_daily_trends` | Job publication trends |
| `vw_pipeline_monitoring` | Batch and quality monitoring |
| `vw_job_explorer` | Enriched job listing exploration |

#### Materialized Views

| View | Purpose |
|---|---|
| `mv_skill_combinations` | Frequently occurring skill combinations |
| `mv_data_engineering_skills` | Skills associated with data engineering roles |

The SQL layer uses joins, common table expressions, window functions, percentile calculations, conditional aggregation and concurrent materialized view refreshes.

## Workflow Orchestration

The pipeline is orchestrated using Apache Airflow 3.1 in a Docker Compose environment.

```mermaid
flowchart LR
    A["Extract"] --> B["Transform"]
    B --> C["Quality Gate"]
    C --> D["Load PostgreSQL"]
    D --> E["Refresh Analytics"]
    E --> F["Validate"]
```

The DAG is scheduled to run daily at 04:00 UTC (09:30 AM IST).

Each task receives the corresponding batch identifier through Airflow XCom, ensuring consistency across the pipeline.

Reliability features include:

- Batch-specific task execution.
- Task-level retries where configured.
- Execution timeouts.
- Protection against overlapping DAG runs.
- Quality-based loading restrictions.
- Centralized task logs.
- Final database and analytics reconciliation.

Both manual and scheduled DAG executions have been verified successfully.

## Interactive Analytics Dashboard

The dashboard connects directly to PostgreSQL analytical views and provides six interactive pages.

| Page | Features |
|---|---|
| Market Overview | Publication trends, employment distribution, regional eligibility and top skills |
| Skill Demand | Skill rankings, regional comparisons, skill combinations and data engineering skills |
| Salary Analytics | Salary distributions, quartiles, employment comparisons and salary transparency |
| Company Intelligence | Company rankings, hiring activity, skill diversity and company profiles |
| Job Explorer | Keyword search, multi-skill filters, location filters, salary filters and application links |
| Pipeline Health | Batch history, quality checks, duplicate rates and record reconciliation |

The dashboard uses a modular architecture with separate database access, visualization components and analytical pages.

Database query results are cached for five minutes to reduce repeated database requests.

## Development Results

The following results were recorded during project development.

### Dataset Snapshot

| Metric | Value |
|---|---:|
| Unique job listings | 289 |
| Unique companies | 246 |
| India-eligible listings | 38 |
| Worldwide listings | 11 |
| Salary disclosure rate | 43.6% |
| Skill extraction coverage | 45.7% |

These statistics represent the collected sample, not the complete global employment market.

### Initial Batch Processing

| Metric | Result |
|---|---:|
| Raw records | 100 |
| Accepted records | 100 |
| Rejected records | 0 |
| Duplicate records removed | 7 |
| Unique processed records | 93 |
| Processed columns | 30 |
| Essential field completeness | 100% |
| Quality checks passed | 10/10 |

### Storage Benchmark

| Storage Format | Initial Batch Size |
|---|---:|
| CSV | 559.88 KB |
| Parquet with Snappy compression | 316.04 KB |

Parquet reduced storage requirements by approximately 43.55% compared with CSV for the initial processed batch.

## Testing and Reliability

The project contains 167 automated test cases, all of which passed during final development testing.

Test coverage includes:

- API response validation and mocked ingestion.
- Pagination and batch completion manifests.
- Raw batch integrity and reconciliation.
- Pydantic schema validation.
- Data cleaning and salary normalization.
- Deduplication and geographic enrichment.
- Technical skill extraction.
- Data quality thresholds.
- CSV and Parquet storage.
- Processed batch validation.
- PostgreSQL-compatible type conversion.
- Database constraints and relational integrity.
- UPSERT behavior and transaction rollback.
- SQL analytical integrity.

Tests use temporary files and mocked HTTP requests where appropriate. Database integration tests require a configured development database.

## Project Structure

```text
job-market-intelligence/
|
|-- airflow/
|   |-- dags/
|   |   `-- job_market_pipeline.py
|   |-- Dockerfile
|   |-- docker-compose.yaml
|   `-- requirements.txt
|
|-- dashboard/
|   |-- components/
|   |-- views/
|   |-- app.py
|   `-- database.py
|
|-- docs/
|   |-- screenshots/
|   |-- architecture.md
|   `-- database_schema.md
|
|-- sql/
|   |-- analytics/
|   |-- schema.sql
|   `-- indexes.sql
|
|-- src/
|   |-- ingestion/
|   |-- validation/
|   |-- transformation/
|   |-- quality/
|   |-- database/
|   `-- config.py
|
|-- tests/
|-- .streamlit/
|-- .env.example
|-- .gitignore
|-- check_dashboard.py
|-- pytest.ini
|-- requirements.txt
|-- requirements-dev.txt
`-- README.md
```

Runtime directories for raw data, processed datasets, rejected records, quality reports and execution logs are generated locally and excluded from version control.

## Getting Started

### Prerequisites

- Python 3.11
- PostgreSQL 17
- Docker Desktop with Docker Compose
- Git

The following setup instructions use Windows PowerShell.

### 1. Clone the Repository

```powershell
git clone https://github.com/Ojashwi-06/job-market-intelligence.git
cd job-market-intelligence
```

### 2. Set Up the Python Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure Environment Variables

```powershell
Copy-Item .env.example .env
```

Update the `.env` file with your PostgreSQL credentials.

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=job_market_intelligence
DB_USER=job_pipeline_user
DB_PASSWORD=your_password_here
```

Do not commit the `.env` file to version control.

### 4. Initialize PostgreSQL

Create a PostgreSQL login role named `job_pipeline_user` with a secure password and a database named `job_market_intelligence`.

Using an administrator account, assign the database and schema permissions required by the pipeline.

Execute the following SQL files against the project database:

```text
sql/schema.sql
sql/indexes.sql
sql/analytics/06_analytical_views.sql
sql/analytics/07_materialized_views.sql
sql/analytics/08_analytics_permissions.sql
```

The SQL scripts can be executed using pgAdmin or the PostgreSQL command-line client.

Verify the database connection:

```powershell
python -m src.database.check_connection
```

### 5. Run the Pipeline Manually

From the project root:

```powershell
python -m src.ingestion.fetch_jobs
python -m src.transformation.transform_jobs
python -m src.database.incremental_load
python -m src.database.refresh_analytics
```

Run these commands sequentially without concurrent ingestion processes when using the manual latest-batch workflow.

The pipeline generates raw JSON files, processed datasets, quality reports and PostgreSQL records.

### 6. Start Apache Airflow

Ensure Docker Desktop and the host PostgreSQL database are running.

Configure PostgreSQL to permit connections from the local Docker environment.

The project uses `host.docker.internal` to connect to PostgreSQL from Airflow containers.

```powershell
cd airflow
```

Create an Airflow-specific environment file:

```powershell
"AIRFLOW_UID=50000" | Set-Content .env
```

Build the custom Airflow image:

```powershell
docker compose build
```

Initialize the Airflow environment:

```powershell
docker compose up airflow-init
```

Start the services:

```powershell
docker compose up -d
```

Open the Airflow interface:

```text
http://localhost:8080
```

Enable the `job_market_intelligence` DAG and trigger a manual run or wait for the scheduled execution.

Return to the project root:

```powershell
cd ..
```

### 7. Launch the Dashboard

```powershell
python -m streamlit run dashboard/app.py
```

Open:

```text
http://localhost:8501
```

The dashboard requires an initialized PostgreSQL database containing processed job records and analytical views.

## Running Tests

Install development dependencies:

```powershell
pip install -r requirements-dev.txt
```

Run the standard test suite:

```powershell
python -m pytest tests/ -v
```

The analytical integrity tests require access to the configured PostgreSQL database.

To enable the additional database integration tests:

```powershell
$env:RUN_DB_TESTS = "1"
python -m pytest tests/ -v
```

Generate a coverage report:

```powershell
python -m pytest tests/ --cov=src --cov-report=term-missing --cov-report=html
```

Open the HTML report:

```powershell
Start-Process htmlcov/index.html
```

Disable the integration test flag after testing:

```powershell
Remove-Item Env:RUN_DB_TESTS
```

Use a populated development database and avoid running integration tests while the ingestion pipeline is actively loading records.

## Technical Challenges and Solutions

### Nested Parquet Data Types

A Pandas-PyArrow compatibility issue occurred when reconstructing nested list data types from Parquet files.

The issue was resolved by implementing a custom Parquet reader that bypasses Pandas-specific metadata reconstruction and restores nested columns as Python lists.

Regression tests verify Parquet round-trip compatibility.

### Duplicate Records and Incremental Loading

API responses may contain repeated listings across pages and ingestion batches.

The pipeline addresses this using GUID-based deduplication, deterministic job identifiers, database uniqueness constraints and transactional UPSERT operations.

Batch membership is stored separately from job attributes to preserve observation history without duplicating job records.

### Batch Consistency in Airflow

Selecting the latest available dataset independently in each Airflow task could cause inconsistent processing.

The pipeline passes an explicit batch identifier between tasks and validates completion manifests, quality reports and processed record counts before loading.

### Database Connectivity from Docker

Airflow runs inside Docker while the project database runs on the host machine.

A project-specific database host environment variable is used to establish connectivity without interfering with Airflow's internal service configuration.

## Current Limitations

- Data is collected from a single remote-job API.
- Skill extraction is rule-based and detects technology mentions rather than confirmed job requirements.
- Geographic eligibility is inferred from location restrictions and does not guarantee applicant eligibility.
- Salaries are annualized but not converted across currencies.
- Publication trends represent collected listings rather than complete market activity.
- Batch membership is preserved, but complete historical versions of job attributes are not stored.
- Pipeline health metrics reflect registered database batches; live task failures and retries are monitored through Airflow.
- PostgreSQL and Streamlit currently run on the host machine, while Airflow runs inside Docker.
- Large-scale performance and index benchmarks have not yet been conducted.

## Future Improvements

- Integrate additional job data sources.
- Implement historical tracking of changes to job attributes.
- Introduce object storage for raw and processed datasets.
- Improve skill extraction using natural language processing.
- Add CI-based automated testing.
- Introduce a dedicated read-only dashboard database role.
- Containerize the complete application stack.
- Benchmark pipeline performance on larger datasets.

## Data Source

Job listings are collected from the [Himalayas Jobs API](https://himalayas.app/jobs/api).

The project is intended for educational purposes and data engineering portfolio development.

## Author

**Ojashwi Tomar**

B.Tech, Computer Science and Engineering  
National Institute of Technology Delhi

[GitHub](https://github.com/Ojashwi-06)

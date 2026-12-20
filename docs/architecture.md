
# System Architecture

The Job Market Intelligence Pipeline follows a layered
ETL architecture with automated orchestration, quality
validation, incremental database loading and analytics.

```mermaid
flowchart TD

    API["Himalayas Jobs API"]

    subgraph ORCHESTRATION["Apache Airflow - Docker Compose"]

        A["Extract Jobs<br/>Pagination and HTTP Retries"]

        B[("Bronze Layer<br/>Raw JSON and Batch Manifests")]

        C["Transform Jobs<br/>Validation, Cleaning, Deduplication<br/>Enrichment and Skill Extraction"]

        R[("Rejected Records")]

        D[("Silver Layer<br/>Processed Parquet and CSV")]

        E{"Data Quality Gate"}

        F["Block Execution<br/>Quality Reports and Logs"]

        G["Incremental Load<br/>Transactional UPSERT"]

        H[("PostgreSQL 17<br/>Relational Data Warehouse")]

        I["Refresh Gold Layer"]

        J[("Gold Layer<br/>7 SQL Views<br/>2 Materialized Views")]

        K["Validate Pipeline<br/>Database Reconciliation"]

        A --> B
        B --> C
        C --> R
        C --> D
        D --> E

        E -->|PASS or WARNINGS| G
        E -->|FAIL| F

        G --> H
        H --> I
        I --> J
        J --> K

    end

    API --> A

    J --> L["Streamlit and Plotly Dashboard"]

    L --> M["Market Overview"]
    L --> N["Skill Demand"]
    L --> O["Salary Analytics"]
    L --> P["Company Intelligence"]
    L --> Q["Job Explorer"]
    L --> S["Pipeline Health"]

    classDef source fill:#E8F0F8,stroke:#7196BA,color:#243447
    classDef bronze fill:#F7E9D9,stroke:#C79B6B,color:#493725
    classDef silver fill:#EEE8F6,stroke:#B2A0CC,color:#40344F
    classDef gold fill:#E1F0E9,stroke:#82B5A5,color:#284A3E
    classDef process fill:#F5F6F8,stroke:#A2A9B3,color:#293241
    classDef failure fill:#F8E3E3,stroke:#D68E8E,color:#633333
    classDef dashboard fill:#F8EDDE,stroke:#E5A878,color:#493725

    class API,H source
    class B bronze
    class D silver
    class J gold
    class A,C,E,G,I,K process
    class F,R failure
    class L,M,N,O,P,Q,S dashboard
```

## Architecture Layers

| Layer | Responsibility | Storage |
|---|---|---|
| Bronze | Preserve original API responses | JSON |
| Silver | Store validated, cleaned and enriched records | Parquet and CSV |
| Warehouse | Maintain relational entities and batch history | PostgreSQL |
| Gold | Provide analytical datasets | SQL and materialized views |
| Presentation | Deliver interactive market insights | Streamlit and Plotly |

## Orchestration

The Airflow DAG executes daily at 04:00 UTC
(09:30 AM IST).

Each run passes an explicit batch identifier between
tasks to maintain consistency across extraction,
transformation, quality validation and database loading.

## Reliability

- HTTP retries and request timeouts
- Batch completion manifests
- Schema validation and rejected record tracking
- Atomic file replacement
- Data quality gates
- Transactional incremental loading
- Duplicate prevention
- Database reconciliation
- 167 passing automated tests

## Deployment Environment

- Apache Airflow runs using Docker Compose.
- PostgreSQL 17 runs on the host machine.
- Streamlit runs in a local Python environment.
- Database credentials are managed using environment variables.

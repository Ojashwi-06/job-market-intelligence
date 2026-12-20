
# Database Schema

The PostgreSQL warehouse uses six relational tables
to manage job listings, companies, technical skills
and ingestion batch history.

```mermaid
erDiagram

    COMPANIES ||--o{ JOBS : publishes
    JOBS ||--o{ JOB_SKILLS : contains
    SKILLS ||--o{ JOB_SKILLS : associated_with
    JOBS ||--o{ JOB_BATCHES : observed_in
    INGESTION_BATCHES ||--o{ JOB_BATCHES : contains

    COMPANIES {
        bigint company_id PK
        text company_slug UK
        text company_name
        timestamptz created_at
        timestamptz updated_at
    }

    JOBS {
        char job_id PK
        text guid UK
        bigint company_id FK
        text title
        text description
        text employment_type
        text currency
        numeric annual_min_salary
        numeric annual_max_salary
        numeric annual_avg_salary
        boolean salary_disclosed
        boolean india_eligible
        boolean is_worldwide
        timestamptz published_at
        timestamptz expires_at
        timestamptz first_seen_at
        timestamptz last_seen_at
    }

    SKILLS {
        bigint skill_id PK
        text skill_name UK
    }

    JOB_SKILLS {
        char job_id PK, FK
        bigint skill_id PK, FK
    }

    INGESTION_BATCHES {
        text batch_id PK
        timestamptz ingested_at
        timestamptz loaded_at
        int raw_count
        int accepted_count
        int rejected_count
        int duplicates_removed
        int processed_count
        text quality_status
    }

    JOB_BATCHES {
        char job_id PK, FK
        text batch_id PK, FK
    }
```

## Design Decisions

- Stable job identifiers prevent duplicate listings.
- Company and skill entities are normalized.
- Job-skill relationships support many-to-many mapping.
- Batch membership tracks when listings were observed.
- First-seen and last-seen timestamps track observations.
- Transactional UPSERT operations support incremental loading.
- Indexes support frequently used analytical queries.

The diagram highlights the principal columns and
relationships. The complete schema, constraints and
indexes are defined in `sql/schema.sql`.

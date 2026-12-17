import logging

from src.database.connection import get_connection


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


EXPECTED_TABLES = {
    "companies",
    "jobs",
    "skills",
    "job_skills",
    "ingestion_batches",
    "job_batches",
}


def check_connection():

    logger.info("Starting database connectivity check")

    with get_connection() as conn:

        with conn.cursor() as cursor:

            # 1. Check database information

            cursor.execute("""
                SELECT
                    current_database(),
                    current_user,
                    current_setting('TimeZone'),
                    version();
            """)

            database, user, timezone, version = (
                cursor.fetchone()
            )

            logger.info("Database: %s", database)
            logger.info("User: %s", user)
            logger.info("Timezone: %s", timezone)
            logger.info("Version: %s", version)

            # 2. Check available tables

            cursor.execute("""
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
                ORDER BY table_name;
            """)

            tables = {
                row[0]
                for row in cursor.fetchall()
            }

            logger.info(
                "Tables detected: %d",
                len(tables),
            )

            for table in sorted(tables):
                logger.info("Table: %s", table)

            # 3. Validate schema availability

            missing_tables = EXPECTED_TABLES - tables

            if missing_tables:
                raise RuntimeError(
                    f"Missing tables: {missing_tables}"
                )

            # 4. Check database read access

            cursor.execute("""
                SELECT COUNT(*) FROM jobs;
            """)

            job_count = cursor.fetchone()[0]

            logger.info(
                "Current job records: %d",
                job_count,
            )

    logger.info("All connectivity checks passed")


if __name__ == "__main__":
    check_connection()
import logging
import time

from src.config import LOG_DIR
from src.database.connection import get_connection


LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_DIR / "analytics_refresh.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ],
    force=True
)

logger = logging.getLogger(__name__)


def refresh_analytics():
    start_time = time.perf_counter()

    logger.info("Starting Gold-layer refresh")

    try:
        with get_connection() as conn:
            with conn.cursor() as cursor:

                cursor.execute("""
                    REFRESH MATERIALIZED VIEW CONCURRENTLY
                    analytics.mv_skill_combinations;
                """)

                logger.info(
                    "Skill combinations refreshed"
                )

                cursor.execute("""
                    REFRESH MATERIALIZED VIEW CONCURRENTLY
                    analytics.mv_data_engineering_skills;
                """)

                logger.info(
                    "Data engineering skills refreshed"
                )

        logger.info("Gold-layer transaction committed")

    except Exception:
        logger.exception("Gold-layer refresh failed")
        raise

    elapsed = time.perf_counter() - start_time

    logger.info(
        "Analytics refresh completed in %.3f seconds",
        elapsed
    )


if __name__ == "__main__":
    refresh_analytics()
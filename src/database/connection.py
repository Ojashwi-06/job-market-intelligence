import logging

import psycopg

from src.config import (
    DB_HOST,
    DB_PORT,
    DB_NAME,
    DB_USER,
    DB_PASSWORD,
    DB_CONNECT_TIMEOUT,
)

logger = logging.getLogger(__name__)


def get_connection():
    """
    Establish and return a PostgreSQL connection.
    """

    if not DB_PASSWORD:
        raise ValueError(
            "DB_PASSWORD is missing. "
            "Configure your .env file."
        )

    try:
        connection = psycopg.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            connect_timeout=DB_CONNECT_TIMEOUT,
            application_name="job_market_intelligence",
            options="-c timezone=UTC",
        )

        logger.info(
            "Connected to PostgreSQL database: %s",
            DB_NAME,
        )

        return connection

    except psycopg.OperationalError:
        logger.exception(
            "Unable to connect to PostgreSQL."
        )
        raise
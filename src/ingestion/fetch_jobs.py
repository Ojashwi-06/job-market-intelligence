import json
import time
import logging
from datetime import datetime, timezone

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.config import (
    API_URL,
    PAGE_SIZE,
    MAX_PAGES,
    REQUEST_TIMEOUT,
    REQUEST_DELAY,
    MAX_RETRIES,
    RAW_DATA_DIR,
    LOG_DIR
)

# Create required directories
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_DIR / "ingestion.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def create_session():
    retry_strategy = Retry(
        total=MAX_RETRIES,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        respect_retry_after_header=True
    )

    adapter = HTTPAdapter(max_retries=retry_strategy)

    session = requests.Session()
    session.mount("https://", adapter)

    return session

def fetch_jobs(session, offset):
    params = {
        "limit": PAGE_SIZE,
        "offset": offset
    }

    response = session.get(
        API_URL,
        params=params,
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError("Invalid API response format.")

    if not isinstance(data.get("jobs"), list):
        raise ValueError("Missing or invalid jobs field.")

    return data

def save_raw_data(data, batch_id, page):
    file_path = (
        RAW_DATA_DIR /
        f"jobs_{batch_id}_page_{page:03d}.json"
    )

    temp_path = file_path.with_suffix(".tmp")

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False
        )

    temp_path.replace(file_path)

    logger.info("Saved: %s", file_path.name)

def run_pipeline():
    batch_id = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    total_jobs = 0
    pages_saved = 0
    seen_guids = set()

    logger.info("Starting ingestion batch: %s", batch_id)

    try:
        with create_session() as session:

            for page in range(1, MAX_PAGES + 1):

                offset = (page - 1) * PAGE_SIZE

                logger.info(
                    "Fetching page %d | Offset: %d",
                    page,
                    offset
                )

                data = fetch_jobs(session, offset)
                jobs = data["jobs"]

                if not jobs:
                    logger.info("No more jobs available.")
                    break

                save_raw_data(data, batch_id, page)

                pages_saved += 1
                total_jobs += len(jobs)

                for job in jobs:
                    if isinstance(job, dict) and job.get("guid"):
                        seen_guids.add(job["guid"])

                logger.info(
                    "Page %d: %d records received",
                    page,
                    len(jobs)
                )

                if len(jobs) < PAGE_SIZE:
                    logger.info("Reached final page.")
                    break

                if page < MAX_PAGES:
                    time.sleep(REQUEST_DELAY)

        if total_jobs == 0:
            raise ValueError("Ingestion produced an empty batch.")

        save_batch_manifest(
            batch_id=batch_id,
            total_jobs=total_jobs,
            unique_jobs=len(seen_guids),
            pages_saved=pages_saved
        )

        logger.info("Ingestion completed successfully.")
        logger.info("Total records: %d", total_jobs)
        logger.info("Unique job identifiers: %d", len(seen_guids))

        return f"jobs_{batch_id}"

    except (requests.RequestException, ValueError, OSError):
        logger.exception("Ingestion pipeline failed.")
        raise


def save_batch_manifest(batch_id, total_jobs, unique_jobs, pages_saved):
    manifest = {
        "batch_id": f"jobs_{batch_id}",
        "status": "COMPLETE",
        "total_records": total_jobs,
        "unique_guids": unique_jobs,
        "pages_saved": pages_saved,
        "completed_at": datetime.now(timezone.utc).isoformat()
    }

    file_path = RAW_DATA_DIR / f"jobs_{batch_id}_manifest.json"
    temp_path = file_path.with_suffix(".tmp")

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=2)

    temp_path.replace(file_path)

    logger.info("Batch manifest saved: %s", file_path.name)

if __name__ == "__main__":
    run_pipeline()
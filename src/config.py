from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
# Load environment variables
load_dotenv(BASE_DIR / ".env")

API_URL = "https://himalayas.app/jobs/api"

PAGE_SIZE = 20
MAX_PAGES = 5
REQUEST_TIMEOUT = 30
REQUEST_DELAY = 2
MAX_RETRIES = 3

RAW_DATA_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DATA_DIR = BASE_DIR / "data" / "processed"
LOG_DIR = BASE_DIR / "logs"
REJECTED_DATA_DIR = BASE_DIR / "data" / "rejected"
QUALITY_REPORT_DIR = BASE_DIR / "data" / "quality"

MIN_ACCEPTANCE_RATE = 95.0
MIN_SALARY_DISCLOSURE = 30.0
MIN_SKILL_COVERAGE = 30.0

# PostgreSQL configuration

DB_HOST = os.getenv(
    "PROJECT_DB_HOST",
    os.getenv("DB_HOST", "localhost")
)
DB_PORT = int(os.getenv("DB_PORT", "5432"))

DB_NAME = os.getenv(
    "DB_NAME",
    "job_market_intelligence"
)

DB_USER = os.getenv(
    "DB_USER",
    "job_pipeline_user"
)

DB_PASSWORD = os.getenv("DB_PASSWORD")

DB_CONNECT_TIMEOUT = 10
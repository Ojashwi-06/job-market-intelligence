from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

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
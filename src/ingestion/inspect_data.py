import json
from pathlib import Path

RAW_DATA_DIR = (
    Path(__file__).resolve().parents[2] / "data" / "raw"
)

files = list(RAW_DATA_DIR.glob("jobs_*.json"))

if not files:
    raise FileNotFoundError("No raw data files found.")

latest_file = max(files, key=lambda f: f.stat().st_mtime)

with open(latest_file, "r", encoding="utf-8") as file:
    data = json.load(file)

print("File:", latest_file.name)

print("\nTop-level keys:")
print(list(data.keys()))

jobs = data.get("jobs", [])

print("\nTotal jobs in batch:", len(jobs))

if jobs:
    print("\nAvailable job fields:")

    for key, value in jobs[0].items():
        print(f"{key}: {type(value).__name__}")

    print("\nFirst job record:")
    print(json.dumps(jobs[0], indent=2))
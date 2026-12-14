import json
from pathlib import Path
from collections import Counter

RAW_DATA_DIR = (
    Path(__file__).resolve().parents[2] / "data" / "raw"
)

files = sorted(RAW_DATA_DIR.glob("jobs_*_page_*.json"))

if not files:
    raise FileNotFoundError("No paginated files found.")

# Select the latest ingestion batch
latest_batch = files[-1].stem.split("_page_")[0]

batch_files = sorted(
    RAW_DATA_DIR.glob(f"{latest_batch}_page_*.json")
)

all_jobs = []

for file_path in batch_files:
    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)
        all_jobs.extend(data["jobs"])

guids = [
    job["guid"]
    for job in all_jobs
    if job.get("guid")
]

counts = Counter(guids)

duplicates = {
    guid: count
    for guid, count in counts.items()
    if count > 1
}

print("Batch:", latest_batch)
print("Total files:", len(batch_files))
print("Total records:", len(all_jobs))
print("Unique GUIDs:", len(counts))
print("Missing GUIDs:", len(all_jobs) - len(guids))
print("Repeated GUIDs:", len(duplicates))
print("Extra duplicate records:", len(guids) - len(counts))

print("\nDuplicate job listings:")

for guid, count in duplicates.items():
    print(f"{count} occurrences | {guid}")
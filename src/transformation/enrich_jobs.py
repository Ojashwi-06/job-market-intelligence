
import hashlib


def generate_job_id(guid):

    return hashlib.sha256(
        guid.encode("utf-8")
    ).hexdigest()


def is_worldwide(locations):

    normalized = {
        location.strip().lower()
        for location in locations
    }

    worldwide_labels = {
        "worldwide",
        "global",
        "anywhere"
    }

    return (
        not normalized
        or bool(normalized & worldwide_labels)
    )


def is_india_eligible(locations):

    if is_worldwide(locations):
        return True

    normalized = {
        location.strip().lower()
        for location in locations
    }

    return "india" in normalized


def enrich_jobs(df):

    df = df.copy()

    # Generate stable internal job identifiers
    df["job_id"] = df["guid"].apply(
        generate_job_id
    )

    # Extract date information
    df["published_date"] = (
        df["published_at"].dt.date
    )

    df["published_month"] = (
        df["published_at"].dt.strftime("%Y-%m")
    )

    # Geographic eligibility indicators
    df["is_worldwide"] = (
        df["location_restrictions"]
        .apply(is_worldwide)
    )

    df["india_eligible"] = (
        df["location_restrictions"]
        .apply(is_india_eligible)
    )

    return df

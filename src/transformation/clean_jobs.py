
import re
import pandas as pd

from bs4 import BeautifulSoup


SALARY_FACTORS = {
    "annual": 1,
    "yearly": 1,
    "monthly": 12,
    "weekly": 52,
    "daily": 260,
    "hourly": 2080
}


COLUMN_MAPPING = {
    "companyName": "company_name",
    "companySlug": "company_slug",
    "employmentType": "employment_type",
    "minSalary": "min_salary",
    "maxSalary": "max_salary",
    "salaryPeriod": "salary_period",
    "locationRestrictions": "location_restrictions",
    "timezoneRestrictions": "timezone_restrictions",
    "parentCategories": "parent_categories",
    "pubDate": "published_at",
    "expiryDate": "expires_at",
    "applicationLink": "application_link"
}


def clean_html(html_text):

    if not html_text:
        return ""

    soup = BeautifulSoup(html_text, "html.parser")

    for tag in soup(["script", "style"]):
        tag.decompose()

    text = soup.get_text(separator=" ", strip=True)

    text = re.sub(r"\s+", " ", text)

    return text.strip()


def normalize_salary(amount, period):

    if pd.isna(amount) or pd.isna(period):
        return None

    factor = SALARY_FACTORS.get(
        str(period).strip().lower()
    )

    if factor is None:
        return None

    return round(float(amount) * factor, 2)


def clean_jobs(records):

    if not records:
        raise ValueError("No validated records to clean.")

    df = pd.DataFrame(records)

    # Standardize column names
    df = df.rename(columns=COLUMN_MAPPING)

    # Remove HTML from descriptions
    df["description"] = df["description"].apply(
        clean_html
    )

    # Clean text columns
    text_columns = [
        "title",
        "company_name",
        "company_slug",
        "employment_type",
        "salary_period",
        "currency"
    ]

    for column in text_columns:

        df[column] = (
            df[column]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    # Standardize salary period and currency
    df["salary_period"] = (
        df["salary_period"].str.lower()
    )

    df["currency"] = df["currency"].str.upper()

    # Convert Unix timestamps to UTC datetime
    df["published_at"] = pd.to_datetime(
        df["published_at"],
        unit="s",
        utc=True,
        errors="coerce"
    )

    df["expires_at"] = pd.to_datetime(
        df["expires_at"],
        unit="s",
        utc=True,
        errors="coerce"
    )

    # Convert salary columns to numeric values
    df["min_salary"] = pd.to_numeric(
        df["min_salary"],
        errors="coerce"
    )

    df["max_salary"] = pd.to_numeric(
        df["max_salary"],
        errors="coerce"
    )

    # Normalize salaries to annual equivalents
    df["annual_min_salary"] = df.apply(
        lambda row: normalize_salary(
            row["min_salary"],
            row["salary_period"]
        ),
        axis=1
    )

    df["annual_max_salary"] = df.apply(
        lambda row: normalize_salary(
            row["max_salary"],
            row["salary_period"]
        ),
        axis=1
    )

    # Calculate midpoint of disclosed salary range
    df["annual_avg_salary"] = (
        df["annual_min_salary"]
        + df["annual_max_salary"]
    ) / 2

    # Identify records containing salary information
    df["salary_disclosed"] = (
        df["min_salary"].notna()
        | df["max_salary"].notna()
    )

    return df

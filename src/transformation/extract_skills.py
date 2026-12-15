
import re

from src.transformation.skill_patterns import (
    SKILL_PATTERNS
)


# Compile regular expressions once
COMPILED_PATTERNS = {
    category: {
        skill: re.compile(pattern, re.IGNORECASE)
        for skill, pattern in skills.items()
    }
    for category, skills in SKILL_PATTERNS.items()
}


def extract_skills(text):

    if not isinstance(text, str) or not text.strip():
        return []

    matched_skills = set()

    for category, skills in COMPILED_PATTERNS.items():

        for skill, pattern in skills.items():

            if pattern.search(text):
                matched_skills.add(skill)

    return sorted(matched_skills)


def extract_skill_categories(text):

    if not isinstance(text, str) or not text.strip():
        return []

    matched_categories = set()

    for category, skills in COMPILED_PATTERNS.items():

        for skill, pattern in skills.items():

            if pattern.search(text):

                matched_categories.add(category)
                break

    return sorted(matched_categories)


def enrich_with_skills(df):

    df = df.copy()

    # Combine title and description
    combined_text = (
        df["title"].fillna("")
        + " "
        + df["description"].fillna("")
    )

    df["skills"] = combined_text.apply(
        extract_skills
    )

    df["skill_categories"] = combined_text.apply(
        extract_skill_categories
    )

    df["skill_count"] = df["skills"].apply(len)

    return df


from src.transformation.extract_skills import (
    extract_skills,
    extract_skill_categories
)


def test_basic_extraction():

    text = "Experience with Python, SQL and Docker."

    assert extract_skills(text) == [
        "Docker", "Python", "SQL"
    ]


def test_case_insensitive():

    text = "PYTHON and docker"

    assert extract_skills(text) == [
        "Docker", "Python"
    ]


def test_alias_normalization():

    text = "Experience with Postgres, K8s and PySpark."

    assert extract_skills(text) == [
        "Apache Spark",
        "Kubernetes",
        "PostgreSQL"
    ]


def test_no_partial_matching():

    skills = extract_skills(
        "JavaScript Developer"
    )

    assert "JavaScript" in skills
    assert "Java" not in skills


def test_duplicate_skills():

    text = "Python, Python and PYTHON."

    assert extract_skills(text) == ["Python"]


def test_empty_description():

    assert extract_skills("") == []
    assert extract_skills(None) == []


def test_special_characters():

    text = "Experience with C++ and C#."

    assert extract_skills(text) == ["C#", "C++"]


def test_skill_categories():

    text = "Python, Apache Spark and PostgreSQL."

    categories = extract_skill_categories(text)

    assert categories == [
        "Data Engineering",
        "Databases",
        "Programming Languages"
    ]


def test_no_skills():

    text = "Excellent communication and leadership."

    assert extract_skills(text) == []

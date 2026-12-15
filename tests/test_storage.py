
import pandas as pd

from src.transformation.storage import load_parquet


def test_parquet_roundtrip(tmp_path):

    df = pd.DataFrame({
        "job_id": ["job-001", "job-002"],
        "title": ["Data Engineer", "Analyst"],
        "skills": pd.Series(
            [["Python", "SQL"], []],
            dtype=pd.ArrowDtype(
                __import__("pyarrow").list_(
                    __import__("pyarrow").string()
                )
            )
        ),
        "skill_count": [2, 0]
    })

    file_path = tmp_path / "test.parquet"

    df.to_parquet(
        file_path,
        engine="pyarrow",
        index=False
    )

    result = load_parquet(file_path)

    assert result.shape == df.shape

    assert result["job_id"].is_unique

    assert result.iloc[0]["skills"] == [
        "Python", "SQL"
    ]

    assert result.iloc[1]["skills"] == []

    assert result["skill_count"].tolist() == [2, 0]

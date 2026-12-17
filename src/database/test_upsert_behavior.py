from datetime import timedelta

from src.database.connection import get_connection

from src.database.queries import UPSERT_JOB


def test_upsert_behavior():

    with get_connection() as conn:

        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT *
                FROM jobs
                ORDER BY job_id
                LIMIT 1;
            """)

            columns = [
                column.name
                for column in cursor.description
            ]

            result = cursor.fetchone()

            if result is None:
                raise RuntimeError(
                    "No jobs available for testing."
                )

            original = dict(
                zip(columns, result)
            )

            print("\n===== ORIGINAL RECORD =====")

            print("Job ID:", original["job_id"])
            print("Title:", original["title"])

            print(
                "First seen:",
                original["first_seen_at"],
            )

            print(
                "Last seen:",
                original["last_seen_at"],
            )

            cursor.execute(
                "SELECT COUNT(*) FROM jobs;"
            )

            original_count = cursor.fetchone()[0]

            # Simulate an updated job listing.
            modified = original.copy()

            modified["title"] = (
                original["title"]
                + " [UPSERT TEST]"
            )

            modified["first_seen_at"] = (
                original["first_seen_at"]
                + timedelta(days=1)
            )

            modified["last_seen_at"] = (
                original["last_seen_at"]
                + timedelta(days=1)
            )

            # Execute the actual UPSERT query.
            cursor.execute(
                UPSERT_JOB,
                modified,
            )

            cursor.execute("""
                SELECT
                    title,
                    first_seen_at,
                    last_seen_at
                FROM jobs
                WHERE job_id = %s;
            """, (original["job_id"],))

            title, first_seen, last_seen = (
                cursor.fetchone()
            )

            cursor.execute(
                "SELECT COUNT(*) FROM jobs;"
            )

            updated_count = cursor.fetchone()[0]

            print("\n===== UPDATED RECORD =====")

            print("Title:", title)
            print("First seen:", first_seen)
            print("Last seen:", last_seen)

            print("\n===== VERIFICATION =====")

            assert title == modified["title"]

            print("Title update: PASS")

            assert (
                first_seen
                == original["first_seen_at"]
            )

            print("First seen preservation: PASS")

            assert (
                last_seen
                == modified["last_seen_at"]
            )

            print("Last seen update: PASS")

            assert original_count == updated_count

            print("Duplicate prevention: PASS")

            # Undo the temporary test modification.
            conn.rollback()

            print("\nTest transaction rolled back.")

            # Verify the original record was restored.
            cursor.execute("""
                SELECT
                    title,
                    first_seen_at,
                    last_seen_at
                FROM jobs
                WHERE job_id = %s;
            """, (original["job_id"],))

            restored = cursor.fetchone()

            assert restored == (
                original["title"],
                original["first_seen_at"],
                original["last_seen_at"],
            )

            print("Original record restored: PASS")

    print("\nAll UPSERT behavior checks passed.")


if __name__ == "__main__":
    test_upsert_behavior()
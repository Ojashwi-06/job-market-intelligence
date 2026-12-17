from uuid import uuid4

from psycopg.errors import UniqueViolation

from src.database.connection import get_connection
from src.database.load_jobs import get_table_counts


def test_transaction_rollback():

    test_id = uuid4().hex

    company_slug = f"rollback-test-{test_id}"
    skill_name = f"ROLLBACK_TEST_{test_id}"

    # Record the original database state.
    with get_connection() as conn:

        with conn.cursor() as cursor:

            before_counts = get_table_counts(
                cursor
            )

    print("\n===== BEFORE TRANSACTION =====")

    for table, count in before_counts.items():
        print(f"{table}: {count}")

    try:

        with get_connection() as conn:

            with conn.cursor() as cursor:

                # First valid operation.
                cursor.execute("""
                    INSERT INTO companies (
                        company_slug,
                        company_name
                    )
                    VALUES (%s, %s);
                """, (
                    company_slug,
                    "Rollback Test Company",
                ))

                print(
                    "\nTemporary company inserted."
                )

                # Second valid operation.
                cursor.execute("""
                    INSERT INTO skills (skill_name)
                    VALUES (%s);
                """, (skill_name,))

                print(
                    "Temporary skill inserted."
                )

                # Deliberately violate uniqueness.
                cursor.execute("""
                    INSERT INTO skills (skill_name)
                    VALUES (%s);
                """, (skill_name,))

                # This statement should never execute.
                raise AssertionError(
                    "Expected constraint violation "
                    "did not occur."
                )

    except UniqueViolation:

        print(
            "\nExpected uniqueness violation detected."
        )

        print(
            "Transaction context exited with error."
        )

    # Use a new connection to verify rollback.
    with get_connection() as conn:

        with conn.cursor() as cursor:

            after_counts = get_table_counts(
                cursor
            )

            cursor.execute("""
                SELECT COUNT(*)
                FROM companies
                WHERE company_slug = %s;
            """, (company_slug,))

            test_company_count = (
                cursor.fetchone()[0]
            )

            cursor.execute("""
                SELECT COUNT(*)
                FROM skills
                WHERE skill_name = %s;
            """, (skill_name,))

            test_skill_count = (
                cursor.fetchone()[0]
            )

    print("\n===== AFTER TRANSACTION =====")

    for table, count in after_counts.items():
        print(f"{table}: {count}")

    print("\n===== VERIFICATION =====")

    assert before_counts == after_counts

    print("Database row counts preserved: PASS")

    assert test_company_count == 0

    print("Temporary company rolled back: PASS")

    assert test_skill_count == 0

    print("Temporary skill rolled back: PASS")

    print("\nAutomatic transaction rollback: PASS")


if __name__ == "__main__":
    test_transaction_rollback()
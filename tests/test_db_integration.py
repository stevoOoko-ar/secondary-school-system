import os
import unittest


@unittest.skipUnless(
    os.getenv("RUN_DB_INTEGRATION_TESTS") == "1",
    "Set RUN_DB_INTEGRATION_TESTS=1 to run live PostgreSQL tests.",
)
class LiveDatabaseIntegrationTests(unittest.TestCase):
    def test_database_connection_and_fee_tables_are_available(self):
        from database.connection import get_connection

        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    select count(*)
                    from information_schema.tables
                    where table_schema='public'
                      and table_name in (
                          'fee_structures',
                          'student_fee_assessments',
                          'fee_payments'
                      )
                    """
                )
                self.assertEqual(cursor.fetchone()[0], 3)

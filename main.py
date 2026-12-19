"""Command-line entry point for the school management system."""

import logging

from database.connection import get_connection
from cli.menu import main_menu


logging.basicConfig(
    filename="ssms.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S%z",
)


def check_database_status():
    connection = None
    try:
        connection = get_connection()
        with connection.cursor() as cursor:
            cursor.execute(
                "select current_database(), current_user, current_schema(), current_date"
            )
            database, user, schema, date = cursor.fetchone()
        print("Database status: ONLINE")
        print("Database:", database)
        print("User:", user)
        print("Schema:", schema)
        print("Date:", date)
    except Exception as error:
        logging.exception("Database connection or startup failure")
        print("Database connection failed:", error)
    finally:
        if connection is not None:
            connection.close()


def main():
    check_database_status()
    main_menu()


if __name__ == "__main__":
    main()
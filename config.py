import os
from dotenv import load_dotenv

load_dotenv(override=True)

def get_database_config():
    """Return PostgreSQL connection settings."""

    required_variables = [
        "DB_HOST",
        "DB_PORT",
        "DB_USER",
        "DB_PASSWORD"
    ]
    database_name = os.getenv("DB_NAME")

    missing_variables = [
        variable for variable in required_variables if not os.getenv(variable)
    ]

    if missing_variables:
        raise RuntimeError(
            f"missing environment variables:  {missing_variables}"
        )
    if not database_name:
        raise RuntimeError("missing environment variables: ['DB_NAME']")

    return {
        "host": os.getenv("DB_HOST"),
        "port": int(os.getenv("DB_PORT")),
        "dbname": database_name,
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD")
    }
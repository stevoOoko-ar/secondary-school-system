
import psycopg
from config import get_database_config


def get_connection():
    """
    Establish and return a PostgreSQL connection.
    """
    return psycopg.connect(**get_database_config())
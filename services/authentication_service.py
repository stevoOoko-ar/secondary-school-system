"""Application user authentication using PBKDF2-SHA256."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from database.connection import get_connection


def _hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("ascii"), 200_000
    ).hex()
    return f"{salt}${digest}"


def _verify_password(password, stored):
    if "$" not in stored:
        return False
    salt, expected = stored.split("$", 1)
    actual = _hash_password(password, salt)
    return secrets.compare_digest(actual, stored)


def create_user(username, password, display_name):
    if len(username.strip()) < 3:
        raise ValueError("Username must contain at least 3 characters.")
    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                insert into application_users
                    (username, password_hash, display_name)
                values (%s, %s, %s)
                returning user_id
                """,
                (username.strip().lower(), _hash_password(password), display_name.strip()),
            )
            return cursor.fetchone()[0]


def authenticate(username, password):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                select user_id, display_name, password_hash,
                       failed_login_attempts, locked_until
                from application_users
                where lower(username) = %s and is_active = TRUE
                """,
                (username.strip().lower(),),
            )
            row = cursor.fetchone()

            if row is None:
                return None

            user_id, display_name, stored, failed_attempts, locked_until = row
            if locked_until and locked_until > datetime.now(timezone.utc):
                return None

            if _verify_password(password, stored):
                cursor.execute(
                    """
                    update application_users
                    set failed_login_attempts=0,
                        locked_until=NULL,
                        last_login_at=current_timestamp
                    where user_id=%s
                    """,
                    (user_id,),
                )
                return {"user_id": user_id, "display_name": display_name}

            failed_attempts = (failed_attempts or 0) + 1
            lock_until = None
            if failed_attempts >= 5:
                lock_until = datetime.now(timezone.utc) + timedelta(minutes=15)
            cursor.execute(
                """
                update application_users
                set failed_login_attempts=%s,
                    locked_until=%s
                where user_id=%s
                """,
                (failed_attempts, lock_until, user_id),
            )
    return None

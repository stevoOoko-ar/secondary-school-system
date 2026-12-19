"""Create a login for the browser application."""

import getpass

from services.authentication_service import create_user


def main():
    username = input("Username: ").strip()
    display_name = input("Display name: ").strip()
    password = getpass.getpass("Password (at least 8 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")
    user_id = create_user(username, password, display_name)
    print(f"Application user created. ID: {user_id}")


if __name__ == "__main__":
    main()

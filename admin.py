from pathlib import Path
from getpass import getpass

from password import (
    hash_password,
    verify_password,
    is_strong_password
)

from database import (
    init_db,
    get_user,
    update_password,
    delete_all_users
)

from authentication import log_event

ADMIN_USERNAME = "admin"
ADMIN_FILE = Path(__file__).resolve().parent / "data" / "admin_hash.txt"


def setup_admin():
    password = getpass("Create administrator password: ")

    if len(password) > 128 or not is_strong_password(password):
        print("Weak password.")
        return

    if password != getpass("Confirm password: "):
        print("Passwords do not match.")
        return

    ADMIN_FILE.parent.mkdir(exist_ok=True)

    ADMIN_FILE.write_text(
        hash_password(password),
        encoding="utf-8"
    )

    print("Administrator configured.")


def main():
    init_db()

    if not ADMIN_FILE.exists():
        setup_admin()
        return

    username = input("Administrator username: ")
    password = getpass("Administrator password: ")

    stored_hash = ADMIN_FILE.read_text(
        encoding="utf-8"
    ).strip()

    if (username != ADMIN_USERNAME
            or len(password) > 128
            or not verify_password(password, stored_hash)):
        log_event(username, "ADMIN_AUTH", False)
        print("Unauthorized.")
        return

    print("\n1. Reset user password")
    print("2. Reset all users")
    print("3. Exit")

    choice = input("Select an option: ")

    if choice == "1":
        username = input("Username: ").strip().lower()

        if get_user(username) is None:
            print("User not found.")
            return

        password = getpass("New password: ")

        if len(password) > 128 or not is_strong_password(password):
            print("Weak password.")
            return

        if password != getpass("Confirm password: "):
            print("Passwords do not match.")
            return

        if update_password(username, hash_password(password)):
            log_event(username, "PASSWORD_RESET", True)
            print("Password reset successfully.")
        else:
            print("Password reset failed.")

    elif choice == "2":
        confirmation = input("Delete all users? Type YES: ")

        if confirmation == "YES":
            delete_all_users()
            log_event(ADMIN_USERNAME, "ADMIN_RESET", True)
            print("All users deleted.")
        else:
            print("Reset cancelled.")

    elif choice == "3":
        return

    else:
        print("Invalid option.")


if __name__ == "__main__":
    main()
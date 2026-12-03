from pathlib import Path
from tempfile import TemporaryDirectory
import database

from password import (
    hash_password,
    verify_password,
    change_password
)


def main():
    with TemporaryDirectory() as folder:
        database.DB_PATH = Path(folder) / "test_users.db"
        database.init_db()

        username = "alice"
        password = "Secure@123"

        template = [0.5, 1.2, -0.3, 0.8]
        model_id = "test_model"

        hashed = hash_password(password)

        print("User registration:",
              database.register_user(
                  username, hashed, template, model_id
              ))

        print("Duplicate username:",
              database.register_user(
                  username, hashed, template, model_id
              ))

        user = database.get_user(username)

        print("User found:", user is not None)

        print("Template stored correctly:",
              user["face_template"] == template)

        print("Model ID correct:",
              user["model_id"] == model_id)

        print("Password verification:",
              verify_password(
                  password, user["password_hash"]
              ))

        updated_hash = change_password(
            password, "NewSecure@456", user["password_hash"]
        )

        print("Password updated:",
              database.update_password(username, updated_hash))

        user = database.get_user(username)

        print("New password verification:",
              verify_password(
                  "NewSecure@456", user["password_hash"]
              ))

        print("Unknown user:",
              database.get_user("unknown") is None)

        database.delete_all_users()

        print("Database reset:",
              database.get_user(username) is None)


if __name__ == "__main__":
    main()
from pathlib import Path
from contextlib import closing
import sqlite3
import json

DB_PATH = Path(__file__).resolve().parent / "data" / "users.db"


def init_db():
    DB_PATH.parent.mkdir(exist_ok=True)

    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY NOT NULL,
                password_hash TEXT NOT NULL,
                face_template TEXT NOT NULL,
                model_id TEXT NOT NULL
            )
        """)

        conn.commit()


def register_user(username, password_hash, template, model_id):
    template = json.dumps(
        list(map(float, template)),
        allow_nan=False
    )

    with closing(sqlite3.connect(DB_PATH)) as conn:
        try:
            conn.execute("""
                INSERT INTO users
                (username, password_hash, face_template, model_id)
                VALUES (?, ?, ?, ?)
            """, (username, password_hash, template, model_id))

            conn.commit()
            return True

        except sqlite3.IntegrityError:
            return False


def get_user(username):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row

        user = conn.execute("""
            SELECT * FROM users
            WHERE username = ?
        """, (username,)).fetchone()

        if user is None:
            return None

        user = dict(user)

        user["face_template"] = json.loads(
            user["face_template"]
        )

        return user


def update_password(username, password_hash):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cursor = conn.execute("""
            UPDATE users
            SET password_hash = ?
            WHERE username = ?
        """, (password_hash, username))

        conn.commit()

        return cursor.rowcount == 1


def delete_all_users():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute("DELETE FROM users")
        conn.commit()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
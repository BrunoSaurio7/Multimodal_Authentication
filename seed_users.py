from pathlib import Path

from database import init_db, register_user, get_user
from password import hash_password
from biometrics import load_model

BASE_DIR = Path(__file__).resolve().parent


def main():
    init_db()

    model = load_model()

    lines = [
        "Demo accounts - initial passwords",
        "Username\tPassword",
        ""
    ]

    for identity, template in zip(
        model["identities"], model["templates"]
    ):
        username = str(identity)
        password = username.capitalize() + "@123"

        user = get_user(username)

        if user is None:
            registered = register_user(
                username,
                hash_password(password),
                template,
                model["model_id"]
            )

            if not registered:
                raise ValueError("User registration failed")

            print("User registered:", username)

        elif user["model_id"] != model["model_id"]:
            raise ValueError(
                "Incompatible biometric model: " + username
            )

        else:
            print("User already exists:", username)

        lines.append(f"{username}\t{password}")

    (BASE_DIR / "data" / "demo_users.txt").write_text(
        "\n".join(lines), encoding="utf-8"
    )

    print("\nDemo users prepared successfully.")


if __name__ == "__main__":
    main()
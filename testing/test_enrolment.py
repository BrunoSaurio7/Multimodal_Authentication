import numpy as np
from getpass import getpass

from database import get_user
from password import verify_password
from biometrics import load_model, verify_face


def main():
    username = input(
        "Enter registered username: "
    ).strip().lower()

    user = get_user(username)

    if user is None:
        print("User not found.")
        return

    model = load_model()

    template = np.asarray(
        user["face_template"], dtype=float
    )

    expected_shape = (int(model["feature_size"]),)

    password = getpass("Enter password: ")

    password_valid = verify_password(
        password, user["password_hash"]
    )

    model_valid = user["model_id"] == model["model_id"]
    dimensions_valid = template.shape == expected_shape
    values_valid = np.all(np.isfinite(template))

    print("\nDatabase verification:")
    print("User registered:", True)
    print("Username:", user["username"])
    print("Password hash stored:", bool(user["password_hash"]))
    print("Password verification:", password_valid)

    print("\nBiometric verification:")
    print("Feature extraction:", model["method"])
    print("Template stored:", template.size > 0)
    print("Template shape:", template.shape)
    print("Expected shape:", expected_shape)
    print("Valid template dimensions:", dimensions_valid)
    print("Valid numerical values:", values_valid)
    print("Compatible model:", model_valid)

    if not all([
        password_valid,
        model_valid,
        dimensions_valid,
        values_valid
    ]):
        return

    filename = input("\nEnter test image path (optional): ")
    filename = filename.strip().strip('"')

    if filename:
        try:
            accepted, distance = verify_face(
                filename, template, model
            )

            print("\nFace verification:")
            print("Distance:", distance)
            print("Threshold:", float(model["threshold"]))
            print("Accepted:", accepted)

        except (OSError, ValueError) as error:
            print(error)


if __name__ == "__main__":
    main()
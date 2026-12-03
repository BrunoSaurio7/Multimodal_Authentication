import numpy as np

from biometrics import (
    DATA_DIR,
    load_model,
    enrol_face,
    verify_face
)


def main():
    model = load_model()

    template = model["templates"][0]

    genuine_files = sorted(
        (DATA_DIR / "validation" / "user01").glob("*.png")
    )

    impostor_files = sorted(
        (DATA_DIR / "validation" / "user02").glob("*.png")
    )

    print("Feature extraction:", model["method"])
    print("Feature dimensions:", int(model["feature_size"]))
    print("Threshold:", float(model["threshold"]))

    print("\nGenuine attempts:")

    for filename in genuine_files:
        accepted, distance = verify_face(
            filename, template, model
        )

        print(filename.name, round(distance, 4), accepted)

    print("\nImpostor attempts:")

    for filename in impostor_files:
        accepted, distance = verify_face(
            filename, template, model
        )

        print(filename.name, round(distance, 4), accepted)

    print("\nEnrolment:")

    photos = sorted(
        (DATA_DIR / "enrolment" / "user01").glob("*.png")
    )

    new_template = enrol_face(photos, model)

    print("Template shape:", new_template.shape)

    print("Template generation correct:",
          np.allclose(template, new_template))

    print("\nDuplicate images:")

    try:
        enrol_face([photos[0]] * 5, model)

    except ValueError as error:
        print(error)

    print("\nInvalid image:")

    try:
        verify_face("invalid.png", template, model)

    except (OSError, ValueError) as error:
        print(error)


if __name__ == "__main__":
    main()
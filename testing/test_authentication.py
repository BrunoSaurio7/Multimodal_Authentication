from io import BytesIO
from PIL import Image

from authentication import authenticate_multimodal
from preprocessing import detect_face


def main():
    cases = [
        (True, True, True),
        (True, False, False),
        (False, True, False),
        (False, False, False)
    ]

    print("AND Fusion Testing:")

    for password, face, expected in cases:
        result = authenticate_multimodal(password, face)

        print("Password:", password,
              "| Face:", face,
              "| Access:", result)

        assert result == expected

    print("All fusion tests passed.")

    print("\nFace Detection Testing:")

    image = BytesIO()

    Image.new("L", (256, 256), 128).save(
        image, format="PNG"
    )

    image.seek(0)

    try:
        detect_face(image)

    except ValueError as error:
        assert str(error) == "No face detected"
        print("No face detection test passed.")

    else:
        raise AssertionError("Invalid image accepted")


if __name__ == "__main__":
    main()
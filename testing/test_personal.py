from pathlib import Path
import cv2
from PIL import Image

from database import get_user
from preprocessing import detect_face
from biometrics import load_model, verify_face


def evaluate_folder(folder, user, model, genuine):
    files = [
        file for file in sorted(folder.iterdir())
        if file.is_file()
        and file.suffix.lower() in (".jpg", ".jpeg", ".png")
    ]

    if not files:
        print("No images found.")
        return

    accepted_count = 0
    detection_failures = 0

    for filename in files:
        accepted = False

        try:
            detect_face(filename)

        except (ValueError, OSError,
                cv2.error, Image.DecompressionBombError) as error:

            detection_failures += 1
            print(filename.name, str(error))

        else:
            accepted, distance = verify_face(
                filename,
                user["face_template"],
                model
            )

            print(filename.name, round(distance, 4), accepted)

        accepted_count += int(accepted)

    total = len(files)

    print("\nTotal attempts:", total)
    print("Accepted:", accepted_count)
    print("Rejected:", total - accepted_count)
    print("Detection failures:", detection_failures)

    if genuine:
        frr = (total - accepted_count) / total
        print(f"FRR: {frr * 100:.2f}%")

    else:
        far = accepted_count / total
        print(f"FAR: {far * 100:.2f}%")


def main():
    model = load_model()

    username = input("Username: ").strip().lower()
    user = get_user(username)

    if user is None:
        print("User not found.")
        return

    if user["model_id"] != model["model_id"]:
        print("Incompatible model.")
        return

    print("Threshold:", float(model["threshold"]))

    folder = input("Genuine test images folder: ")
    folder = Path(folder.strip().strip('"'))

    if not folder.is_dir():
        print("Invalid folder.")
        return

    print("\nGENUINE ATTEMPTS")

    evaluate_folder(folder, user, model, True)

    folder = input("\nImpostor images folder (optional): ")
    folder = folder.strip().strip('"')

    if folder:
        folder = Path(folder)

        if not folder.is_dir():
            print("Invalid folder.")
            return

        print("\nIMPOSTOR ATTEMPTS")

        evaluate_folder(folder, user, model, False)


if __name__ == "__main__":
    main()
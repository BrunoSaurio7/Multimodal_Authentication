from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from sklearn.datasets import fetch_lfw_people
import cv2

DATA_DIR = Path(__file__).resolve().parent / "data"

IMAGE_SIZE = (64, 64)

N_DEMO_USERS = 5
N_ENROLMENT = 5
N_VALIDATION = 10
N_TEST = 10


def prepare_face(image):
    image = ImageOps.exif_transpose(image)
    image = image.convert("L")
    return ImageOps.fit(image, IMAGE_SIZE)


def load_face(filename):
    with Image.open(filename) as image:

        if image.format not in ("JPEG", "PNG"):
            raise ValueError("Invalid image format")

        if image.width * image.height > 4000000:
            raise ValueError("Image is too large")

        image = prepare_face(image)

        return np.asarray(image, dtype=float) / 255.0

def detect_face(filename):
    with Image.open(filename) as image:
        if image.format not in ("JPEG", "PNG"):
            raise ValueError("Invalid image format")

        if image.width * image.height > 4000000:
            raise ValueError("Image is too large")

        image = ImageOps.exif_transpose(image)
        gray = np.asarray(image.convert("L"))

    height, width = gray.shape

    if max(height, width) < 320:
        scale = 320 / max(height, width)

        gray = cv2.resize(
            gray, None, fx=scale, fy=scale,
            interpolation=cv2.INTER_CUBIC
        )

    gray = cv2.equalizeHist(gray)

    detector = cv2.CascadeClassifier(
        cv2.data.haarcascades
        + "haarcascade_frontalface_default.xml"
    )

    if detector.empty():
        raise ValueError("Face detector unavailable")

    faces = detector.detectMultiScale(
        gray,
        scaleFactor=1.05,
        minNeighbors=6,
        minSize=(30, 30)
    )

    if len(faces) == 0:
        padding = int(min(gray.shape) * 0.20)

        padded = cv2.copyMakeBorder(
            gray,
            padding, padding, padding, padding,
            cv2.BORDER_REPLICATE
        )

        faces = detector.detectMultiScale(
            padded,
            scaleFactor=1.05,
            minNeighbors=5,
            minSize=(30, 30)
        )

    if len(faces) == 0:
        raise ValueError("No face detected")

    if len(faces) > 1:
        raise ValueError("Multiple faces detected")

    return True

def load_samples(split):
    counts = {
        "enrolment": N_ENROLMENT,
        "validation": N_VALIDATION,
        "test": N_TEST
    }

    images = []
    labels = []

    for i in range(N_DEMO_USERS):
        username = f"user{i + 1:02d}"
        folder = DATA_DIR / split / username

        files = sorted(folder.glob("*.png"))

        if len(files) != counts[split]:
            raise ValueError(
                "Incorrect number of samples: " + str(folder)
            )

        for filename in files:
            images.append(load_face(filename))
            labels.append(username)

    return np.array(images), np.array(labels)


def prepare_dataset():
    DATA_DIR.mkdir(exist_ok=True)

    splits = ["enrolment", "validation", "test"]

    if all((DATA_DIR / split).exists() for split in splits):
        for split in splits:
            load_samples(split)

        print("Dataset already prepared.")
        return

    if any((DATA_DIR / split).exists() for split in splits):
        raise ValueError("Incomplete existing dataset")

    n_samples = N_ENROLMENT + N_VALIDATION + N_TEST

    print("Loading LFW dataset...")

    dataset = fetch_lfw_people(
        data_home=str(DATA_DIR),
        min_faces_per_person=n_samples,
        resize=1.0,
        color=False
    )

    images = dataset.images
    labels = dataset.target

    identities = np.unique(labels)

    if len(identities) < N_DEMO_USERS:
        raise ValueError("Not enough identities")

    identities = identities[:N_DEMO_USERS]

    rng = np.random.default_rng(42)

    scale = 255.0 if images.max() <= 1.0 else 1.0

    for i, identity in enumerate(identities):
        username = f"user{i + 1:02d}"

        indices = np.flatnonzero(labels == identity)
        indices = rng.permutation(indices)[:n_samples]

        for j, index in enumerate(indices):
            pixels = np.rint(images[index] * scale)
            pixels = np.clip(pixels, 0, 255).astype(np.uint8)

            image = prepare_face(Image.fromarray(pixels))

            if j < N_ENROLMENT:
                split = "enrolment"

            elif j < N_ENROLMENT + N_VALIDATION:
                split = "validation"

            else:
                split = "test"

            folder = DATA_DIR / split / username
            folder.mkdir(parents=True, exist_ok=True)

            image.save(folder / f"face_{j + 1:02d}.png")

    print("Demo identities:", N_DEMO_USERS)
    print("Enrolment samples:", N_DEMO_USERS * N_ENROLMENT)
    print("Validation samples:", N_DEMO_USERS * N_VALIDATION)
    print("Testing samples:", N_DEMO_USERS * N_TEST)
    print("Dataset prepared successfully.")


if __name__ == "__main__":
    prepare_dataset()
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageOps

DATA_DIR = Path(__file__).resolve().parent / "data"

IMAGE_SIZE = (64, 64)
PHOTO_FORMATS = ("JPEG", "PNG")
PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png"}
CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"

N_DEMO_USERS = 5
N_ENROLMENT = 5
N_VALIDATION = 10
N_TEST = 10

SPLIT_COUNTS = {
    "enrolment": N_ENROLMENT,
    "validation": N_VALIDATION,
    "test": N_TEST,
}

def detection_image(image):
    longest_side = max(image.size)
    target_side = min(1024, max(320, longest_side))
    scale = target_side / longest_side

    size = (
        max(1, round(image.width * scale)),
        max(1, round(image.height * scale)),
    )
    image = image.resize(size, Image.Resampling.BILINEAR)

    if "A" in image.getbands() or "transparency" in image.info:
        foreground = image.convert("RGBA")
        background = Image.new("RGBA", size, "white")
        image = Image.alpha_composite(background, foreground)

    return np.asarray(image.convert("L"))

def face_box(gray):
    detector = cv2.CascadeClassifier(CASCADE_PATH)
    if detector.empty():
        raise ValueError("Face detector unavailable")

    equalized = cv2.equalizeHist(gray)
    boxes = detector.detectMultiScale(
        equalized, scaleFactor=1.05, minNeighbors=6, minSize=(30, 30)
    )
    padding = 0

    if len(boxes) == 0:
        padding = int(min(gray.shape) * 0.20)
        padded = cv2.copyMakeBorder(
            equalized, padding, padding, padding, padding,
            cv2.BORDER_REPLICATE,
        )
        boxes = detector.detectMultiScale(
            padded, scaleFactor=1.05, minNeighbors=5, minSize=(30, 30)
        )

    if len(boxes) == 0:
        raise ValueError("No face detected")
    if len(boxes) > 1:
        raise ValueError("Multiple faces detected")

    x, y, width, height = map(int, boxes[0])
    return x - padding, y - padding, width, height

def crop_face(image):
    gray = detection_image(image)
    x, y, face_width, face_height = face_box(gray)
    height, width = gray.shape

    # Leave a consistent margin around the detected face.
    side = round(max(face_width, face_height) * 1.20)
    left = x + (face_width - side) // 2
    top = y + (face_height - side) // 2
    right = left + side
    bottom = top + side

    crop = gray[
        max(0, top):min(height, bottom),
        max(0, left):min(width, right),
    ]
    if crop.size == 0:
        raise ValueError("Invalid face crop")

    if left < 0 or top < 0 or right > width or bottom > height:
        crop = cv2.copyMakeBorder(
            crop,
            max(0, -top), max(0, bottom - height),
            max(0, -left), max(0, right - width),
            cv2.BORDER_REPLICATE,
        )

    face = Image.fromarray(crop).resize(IMAGE_SIZE, Image.Resampling.LANCZOS)
    low, high = face.getextrema()
    if low == high:
        raise ValueError("Invalid face image")

    return face

def load_face(filename):
    try:
        with Image.open(filename, formats=PHOTO_FORMATS) as image:
            oriented = ImageOps.exif_transpose(image)
            face = crop_face(oriented)
    except Image.DecompressionBombError as error:
        raise ValueError("Image is too large to decode") from error
    except (OSError, SyntaxError) as error:
        raise ValueError("Upload a readable JPG, JPEG or PNG image") from error
    except cv2.error as error:
        raise ValueError("Face detection failed") from error

    return np.asarray(face, dtype=float) / 255.0

def detect_face(filename):
    load_face(filename)
    return True

def sample_files(split, username):
    folder = DATA_DIR / split / username
    files = sorted(folder.glob("*.png"))
    if len(files) != SPLIT_COUNTS[split]:
        raise ValueError(f"Incorrect number of samples: {folder}")
    return files

def load_samples(split):
    images = []
    labels = []

    for number in range(1, N_DEMO_USERS + 1):
        username = f"user{number:02d}"
        for filename in sample_files(split, username):
            images.append(load_face(filename))
            labels.append(username)

    return np.array(images), np.array(labels)

def lfw_photo(pixels, scale):
    pixels = np.rint(pixels * scale)
    return Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8))

def prepare_dataset():
    DATA_DIR.mkdir(exist_ok=True)
    split_dirs = [DATA_DIR / split for split in SPLIT_COUNTS]
    version_file = DATA_DIR / "lfw_full_frame.txt"

    if any(folder.exists() for folder in split_dirs):
        if not version_file.exists():
            raise ValueError("Use a clean copy to prepare the full-frame LFW dataset")

        for split in SPLIT_COUNTS:
            for number in range(1, N_DEMO_USERS + 1):
                sample_files(split, f"user{number:02d}")

        print("Dataset already prepared.")
        return

    from sklearn.datasets import fetch_lfw_people

    print("Loading LFW dataset...")
    dataset = fetch_lfw_people(
        data_home=str(DATA_DIR),
        min_faces_per_person=sum(SPLIT_COUNTS.values()),
        resize=1.0,
        color=False,
        slice_=(slice(0, 250), slice(0, 250)),
    )

    rng = np.random.default_rng(42)
    scale = 255.0 if dataset.images.max() <= 1.0 else 1.0
    needed = N_ENROLMENT + N_VALIDATION
    selected_users = []

    for identity in np.unique(dataset.target):
        indices = rng.permutation(np.flatnonzero(dataset.target == identity))

        # Reserve these photos before running detection on calibration photos.
        test_indices = indices[:N_TEST]
        usable = []

        for index in indices[N_TEST:]:
            photo = lfw_photo(dataset.images[index], scale)
            try:
                crop_face(photo)
            except ValueError:
                continue

            usable.append(photo)
            if len(usable) == needed:
                break

        if len(usable) != needed:
            continue

        selected_users.append({
            "enrolment": usable[:N_ENROLMENT],
            "validation": usable[N_ENROLMENT:],
            "test": [lfw_photo(dataset.images[i], scale) for i in test_indices],
        })
        if len(selected_users) == N_DEMO_USERS:
            break

    if len(selected_users) != N_DEMO_USERS:
        raise ValueError("Not enough LFW identities with usable calibration photos")

    for number, samples in enumerate(selected_users, start=1):
        for split, photos in samples.items():
            folder = DATA_DIR / split / f"user{number:02d}"
            folder.mkdir(parents=True, exist_ok=True)

            for index, photo in enumerate(photos, start=1):
                photo.save(folder / f"face_{index:02d}.png")

    version_file.write_text(
        "Full-frame LFW with automatic face cropping\n", encoding="utf-8"
    )
    print("Demo identities:", N_DEMO_USERS)
    for split, count in SPLIT_COUNTS.items():
        print(f"{split.capitalize()} samples:", N_DEMO_USERS * count)

if __name__ == "__main__":
    prepare_dataset()
from pathlib import Path
from io import BytesIO
import hashlib
import numpy as np

from preprocessing import load_face, load_samples

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "models"

GRID_SIZE = 4
ENROLMENT_SAMPLES = 5


def calculate_lbp(image):
    center = image[1:-1, 1:-1]

    neighbors = [
        image[:-2, :-2],
        image[:-2, 1:-1],
        image[:-2, 2:],
        image[1:-1, 2:],
        image[2:, 2:],
        image[2:, 1:-1],
        image[2:, :-2],
        image[1:-1, :-2]
    ]

    lbp = np.zeros(center.shape, dtype=np.uint8)

    for neighbor in neighbors:
        bit = (neighbor >= center).astype(np.uint8)
        lbp = (lbp << 1) | bit

    return lbp


def lbp_histogram(lbp, grid_size=4):
    features = []

    rows = np.array_split(lbp, grid_size, axis=0)

    for row in rows:
        regions = np.array_split(
            row, grid_size, axis=1
        )

        for region in regions:
            hist = np.bincount(
                region.reshape(-1), minlength=256
            ).astype(float)

            hist = hist / hist.sum()

            features.append(hist)

    return np.concatenate(features) / (grid_size ** 2)


def project_face(image, model):
    if not np.all(np.isfinite(image)) or image.std() == 0:
        raise ValueError("Invalid face image")

    lbp = calculate_lbp(image)

    return lbp_histogram(
        lbp, int(model["grid_size"])
    )


def extract_features(filename, model):
    image = load_face(filename)

    return project_face(image, model)


def create_templates(features, labels):
    identities = np.unique(labels)
    templates = []

    for identity in identities:
        group = features[labels == identity]
        templates.append(group.mean(axis=0))

    return identities, np.array(templates)


def calculate_distance(features, template):
    return np.sum(np.abs(features - template))


def calculate_scores(features, labels, identities, templates):
    genuine = []
    impostor = []

    for probe, label in zip(features, labels):

        for identity, template in zip(identities, templates):
            distance = calculate_distance(probe, template)

            if label == identity:
                genuine.append(distance)

            else:
                impostor.append(distance)

    return np.array(genuine), np.array(impostor)


def select_threshold(genuine, impostor):
    thresholds = np.unique(
        np.concatenate(([0.0], genuine, impostor))
    )

    best = (float("inf"), float("inf"))
    best_threshold = 0.0

    for threshold in thresholds:
        far = np.mean(impostor <= threshold)
        frr = np.mean(genuine > threshold)

        error = (far + frr) / 2

        if (error, far) < best:
            best = (error, far)
            best_threshold = threshold

    return best_threshold


def prepare_model():
    X_enrol, y_enrol = load_samples("enrolment")
    X_val, y_val = load_samples("validation")

    model = {"grid_size": GRID_SIZE}

    F_enrol = np.array([
        project_face(image, model)
        for image in X_enrol
    ])

    F_val = np.array([
        project_face(image, model)
        for image in X_val
    ])

    identities, templates = create_templates(
        F_enrol, y_enrol
    )

    genuine, impostor = calculate_scores(
        F_val, y_val, identities, templates
    )

    threshold = select_threshold(genuine, impostor)

    far = np.mean(impostor <= threshold)
    frr = np.mean(genuine > threshold)

    MODEL_DIR.mkdir(exist_ok=True)

    np.savez_compressed(
        MODEL_DIR / "face_model.npz",
        method="LBP",
        grid_size=GRID_SIZE,
        feature_size=templates.shape[1],
        identities=identities,
        templates=templates,
        threshold=threshold,
        far=far,
        frr=frr
    )

    print("Feature extraction: LBP")
    print("Grid size:", GRID_SIZE, "x", GRID_SIZE)
    print("Feature dimensions:", templates.shape[1])
    print("Enrolment samples:", len(X_enrol))
    print("Templates shape:", templates.shape)
    print("Genuine scores:", len(genuine))
    print("Impostor scores:", len(impostor))
    print("Threshold:", threshold)
    print("Validation FAR:", far)
    print("Validation FRR:", frr)
    print("Balanced accuracy:", 1 - (far + frr) / 2)
    print("Face model saved successfully.")


def load_model():
    raw = (MODEL_DIR / "face_model.npz").read_bytes()

    with np.load(BytesIO(raw), allow_pickle=False) as data:
        model = {key: data[key] for key in data.files}

    model["model_id"] = hashlib.sha256(raw).hexdigest()

    return model


def enrol_face(filenames, model):
    if len(filenames) != ENROLMENT_SAMPLES:
        raise ValueError("Five face images are required")

    features = []
    samples = set()

    for filename in filenames:
        image = load_face(filename)

        sample = image.tobytes()

        if sample in samples:
            raise ValueError("Duplicate face image")

        samples.add(sample)

        features.append(
            project_face(image, model)
        )

    return np.mean(features, axis=0)


def verify_face(filename, template, model):
    features = extract_features(filename, model)
    template = np.asarray(template, dtype=float)

    if template.shape != features.shape:
        raise ValueError("Invalid biometric template")

    if not np.all(np.isfinite(template)):
        raise ValueError("Invalid biometric template")

    distance = calculate_distance(features, template)
    threshold = float(model["threshold"])

    return bool(distance <= threshold), float(distance)


if __name__ == "__main__":
    prepare_model()
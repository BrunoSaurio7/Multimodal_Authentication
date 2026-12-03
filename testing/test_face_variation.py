from pathlib import Path
import numpy as np

from biometrics import (
    load_model,
    extract_features,
    calculate_distance
)

from database import get_user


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

    folder = input("Image folder: ").strip().strip('"')
    folder = Path(folder)

    template = np.asarray(user["face_template"])
    threshold = float(model["threshold"])

    features = []
    names = []

    print("\nThreshold:", round(threshold, 4))
    print("\nDistances to stored template:")

    for filename in sorted(folder.iterdir()):

        if filename.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            continue

        feature = extract_features(filename, model)
        distance = calculate_distance(feature, template)

        features.append(feature)
        names.append(filename.name)

        print(filename.name,
              round(distance, 4),
              distance <= threshold)

    print("\nDistances between images:")

    for i in range(len(features)):
        for j in range(i + 1, len(features)):

            distance = calculate_distance(
                features[i], features[j]
            )

            print(names[i], names[j], round(distance, 4))


if __name__ == "__main__":
    main()
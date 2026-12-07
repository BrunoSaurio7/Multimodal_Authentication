from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import cv2
from PIL import Image

from preprocessing import DATA_DIR, detect_face

from biometrics import (
    load_model,
    extract_features,
    calculate_distance
)

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def show_metrics(genuine, impostor):
    far = np.mean(impostor)
    frr = 1 - np.mean(genuine)

    balanced_accuracy = 1 - (far + frr) / 2

    print(f"FAR: {far * 100:.2f}%")
    print(f"FRR: {frr * 100:.2f}%")
    print(f"Balanced accuracy: {balanced_accuracy * 100:.2f}%")


def main():
    model = load_model()

    identities = model["identities"]
    templates = model["templates"]
    threshold = float(model["threshold"])

    genuine_scores = []
    impostor_scores = []

    genuine_results = []
    impostor_results = []

    detected_images = 0
    total_images = 0

    for username in identities:

        folder = DATA_DIR / "test" / str(username)
        files = sorted(folder.glob("*.png"))

        if len(files) != 10:
            raise ValueError("Incorrect number of test images")

        for filename in files:

            total_images += 1
            detected = False

            try:
                detect_face(filename)
                detected = True
                detected_images += 1

            except (ValueError, OSError,
                    cv2.error, Image.DecompressionBombError):
                pass

            features = extract_features(filename, model)

            for identity, template in zip(identities, templates):

                distance = calculate_distance(
                    features, template
                )

                accepted = detected and distance <= threshold

                if username == identity:
                    genuine_scores.append(distance)
                    genuine_results.append(accepted)

                else:
                    impostor_scores.append(distance)
                    impostor_results.append(accepted)

    genuine_scores = np.array(genuine_scores)
    impostor_scores = np.array(impostor_scores)

    genuine_results = np.array(genuine_results)
    impostor_results = np.array(impostor_results)

    print("\nFINAL BIOMETRIC EVALUATION")

    print("Method:", model["method"])
    print("Threshold:", threshold)
    print("Test images:", total_images)
    print("Genuine comparisons:", len(genuine_scores))
    print("Impostor comparisons:", len(impostor_scores))

    print("\nFACE DETECTION")

    print("Detected images:", detected_images)
    print("Rejected images:", total_images - detected_images)

    print(f"Detection rate: "
          f"{detected_images / total_images * 100:.2f}%")

    print("\nLBP ONLY")

    show_metrics(
        genuine_scores <= threshold,
        impostor_scores <= threshold
    )

    print("\nFACE DETECTION + LBP")

    show_metrics(
        genuine_results,
        impostor_results
    )

    print("\nCONFUSION MATRIX")

    print("True accepts:", np.sum(genuine_results))
    print("False rejects:", np.sum(~genuine_results))
    print("False accepts:", np.sum(impostor_results))
    print("True rejects:", np.sum(~impostor_results))

    RESULTS_DIR.mkdir(exist_ok=True)

    bins = np.histogram_bin_edges(
        np.concatenate((genuine_scores, impostor_scores)),
        bins=20
    )

    plt.figure(figsize=(9, 5))

    plt.hist(
        genuine_scores, bins=bins,
        density=True, alpha=0.6,
        label="Genuine"
    )

    plt.hist(
        impostor_scores, bins=bins,
        density=True, alpha=0.6,
        label="Impostor"
    )

    plt.axvline(
        threshold,
        color="black",
        linestyle="--",
        label=f"Threshold = {threshold:.4f}"
    )

    plt.xlabel("L1 Distance")
    plt.ylabel("Density")
    plt.title("Genuine and Impostor Score Distributions")
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        RESULTS_DIR / "score_distribution.png",
        dpi=200
    )

    plt.show()


if __name__ == "__main__":
    main()
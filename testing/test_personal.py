from pathlib import Path
import numpy as np
from biometrics import load_model, verify_face
from database import get_user
from preprocessing import PHOTO_EXTENSIONS, sample_files
from testing.report_plots import FaceScores, RESULTS_DIR, save_report_plots

PROJECT_DIR = Path(__file__).resolve().parents[2]

def photo_files(prompt):
    value = input(f"{prompt}: ").strip().strip('"')
    if not value:
        raise ValueError("Enter a photo directory.")

    folder = Path(value)
    if not folder.is_dir():
        raise ValueError(f"Folder not found: {folder}")

    files = sorted(
        file for file in folder.rglob("*")
        if file.is_file() and file.suffix.lower() in PHOTO_EXTENSIONS
    )
    if not files:
        raise ValueError(f"No JPG, JPEG or PNG photos in {folder}")

    return files

def evaluate(files, name, template, model):
    group = FaceScores(name)
    for filename in files:
        try:
            _, distance = verify_face(filename, template, model)
        except ValueError as error:
            group.unavailable += 1
            print(f"{name} / {filename.name}: {error}")
        else:
            group.scores.append(distance)

    return group

def main():
    model = load_model()
    username = input("Username enrolled with your own photos: ").strip().lower()

    if username in model["identities"]:
        raise SystemExit("Use your personal account, not an LFW demo account")

    user = get_user(username)
    if user is None:
        raise SystemExit("User not found.")
    if user["model_id"] != model["model_id"]:
        raise SystemExit("Account needs to be enrolled with the current model")

    template = np.asarray(user["face_template"], dtype=float)
    if template.shape != (int(model["feature_size"]),) or not np.all(np.isfinite(template)):
        raise SystemExit("Invalid face template.")

    try:
        genuine_files = photo_files("Your reserved genuine photos directory")
        local_impostors = photo_files("Friends and family impostor photos directory")

        lfw_impostors = [
            file
            for identity in model["identities"]
            for file in sample_files("test", str(identity))
        ]
    except ValueError as error:
        raise SystemExit(str(error)) from error

    groups = [
        evaluate(genuine_files, "Personal genuine", template, model),
        evaluate(local_impostors, "Friends and family", template, model),
        evaluate(lfw_impostors, "LFW impostors", template, model),
    ]
    threshold = float(model["threshold"])
    print(f"\nFixed threshold: {threshold:.4f}")

    for group, genuine in zip(groups, (True, False, False)):
        accepted = group.accepted(threshold)
        rejected_by_distance = len(group.scores) - accepted

        print(f"\n{group.name}")
        print(f"Attempts: {group.total} | Accepted: {accepted}")
        print(f"Rejected by distance: {rejected_by_distance}")
        print(f"Rejected before matching: {group.unavailable}")
        if genuine:
            print(f"FRR: {(group.total - accepted) / group.total:.2%}")
        else:
            print(f"FAR: {accepted / group.total:.2%}")

    output = RESULTS_DIR / "personal"
    save_report_plots(groups, threshold, output)
    print(f"Plots saved in {output}")

if __name__ == "__main__":
    main()
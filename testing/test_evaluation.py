from biometrics import calculate_distance, extract_features, load_model
from preprocessing import sample_files
from testing.report_plots import FaceScores, RESULTS_DIR, save_report_plots

def main():
    model = load_model()
    identities = model["identities"]
    templates = model["templates"]
    threshold = float(model["threshold"])

    if len(identities) < 2:
        raise ValueError("At least two LFW identities are required")

    genuine = FaceScores("LFW genuine")
    impostor = FaceScores("LFW impostors")

    for username in identities:
        for filename in sample_files("test", str(username)):
            try:
                features = extract_features(filename, model)
            except ValueError as error:
                genuine.unavailable += 1
                impostor.unavailable += len(identities) - 1
                print(f"{username}/{filename.name}: {error}")
                continue

            for identity, template in zip(identities, templates):
                distance = float(calculate_distance(features, template))
                group = genuine if username == identity else impostor
                group.scores.append(distance)

    true_accepts = genuine.accepted(threshold)
    false_accepts = impostor.accepted(threshold)
    false_rejects = genuine.total - true_accepts
    true_rejects = impostor.total - false_accepts
    far = false_accepts / impostor.total
    frr = false_rejects / genuine.total

    print("\nLFW BIOMETRIC EVALUATION")
    print(f"Threshold: {threshold:.4f}")
    print(f"Test photos: {genuine.total}")
    print(f"Photos rejected before matching: {genuine.unavailable}")
    print(f"Genuine attempts: {genuine.total}")
    print(f"Impostor attempts: {impostor.total}")
    print(f"True accepts: {true_accepts} | False rejects: {false_rejects}")
    print(f"False accepts: {false_accepts} | True rejects: {true_rejects}")
    print(f"FAR: {far:.2%} | FRR: {frr:.2%}")
    print(f"Balanced accuracy: {1 - (far + frr) / 2:.2%}")

    output = RESULTS_DIR / "lfw"
    save_report_plots([genuine, impostor], threshold, output)
    print(f"Plots saved in {output}")

if __name__ == "__main__":
    main()
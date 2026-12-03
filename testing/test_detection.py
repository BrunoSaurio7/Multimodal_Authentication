from preprocessing import DATA_DIR, detect_face


def main():
    passed = 0
    failed = 0

    for split in ("enrolment", "validation"):
        print("\nDataset:", split)

        for filename in sorted(
            (DATA_DIR / split).rglob("*.png")
        ):
            try:
                detect_face(filename)
                passed += 1

            except ValueError as error:
                failed += 1
                print(filename.parent.name,
                      filename.name, str(error))

    total = passed + failed

    print("\nTotal images:", total)
    print("Detected:", passed)
    print("Failed:", failed)

    if total:
        print("Detection rate:", passed / total * 100, "%")


if __name__ == "__main__":
    main()
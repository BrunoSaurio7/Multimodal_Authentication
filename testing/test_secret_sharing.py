from pathlib import Path
from tempfile import TemporaryDirectory

from secret_sharing import (
    PRIME,
    split_secret,
    reconstruct_secret,
    setup_secret,
    verify_shared_secret
)


def main():
    secret = 123456789

    share1, share2 = split_secret(secret)

    assert reconstruct_secret(share1, share2) == secret

    print("Secret reconstruction: PASS")

    try:
        reconstruct_secret(share1, None)

    except ValueError:
        print("Single share rejection: PASS")

    else:
        raise AssertionError("Single share accepted")

    with TemporaryDirectory() as folder:
        directory = Path(folder)

        setup_secret(directory)

        cases = [
            (True, True, True),
            (True, False, False),
            (False, True, False),
            (False, False, False)
        ]

        for password, face, expected in cases:

            result = verify_shared_secret(
                password, face, directory
            )

            assert result == expected

            print("Password:", password,
                  "| Face:", face,
                  "| Secret verified:", result,
                  "| PASS")

        file = directory / "face_share.txt"

        share = int(file.read_text())

        file.write_text(str((share + 1) % PRIME))

        assert not verify_shared_secret(
            True, True, directory
        )

        print("Modified share rejection: PASS")

        file.unlink()

        assert not verify_shared_secret(
            True, True, directory
        )

        print("Missing share rejection: PASS")

    print("\nAll secret sharing tests passed.")


if __name__ == "__main__":
    main()
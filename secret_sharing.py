from pathlib import Path
import secrets
import hashlib
import hmac

DATA_DIR = Path(__file__).resolve().parent / "data"

PRIME = 2**127 - 1


def hash_secret(secret):
    return hashlib.sha256(str(secret).encode()).hexdigest()


def split_secret(secret):
    a = secrets.randbelow(PRIME)

    share1 = (secret + a) % PRIME
    share2 = (secret + 2 * a) % PRIME

    return share1, share2


def reconstruct_secret(share1, share2):
    if share1 is None or share2 is None:
        raise ValueError("Both shares are required")

    if not (0 <= share1 < PRIME and 0 <= share2 < PRIME):
        raise ValueError("Invalid share")

    return (2 * share1 - share2) % PRIME


def setup_secret(directory=DATA_DIR):
    directory.mkdir(parents=True, exist_ok=True)

    files = [
        directory / "password_share.txt",
        directory / "face_share.txt",
        directory / "secret_hash.txt"
    ]

    if all(file.exists() for file in files):
        print("Secret sharing already configured.")
        return

    if any(file.exists() for file in files):
        raise ValueError("Incomplete secret sharing configuration")

    secret = secrets.randbelow(PRIME - 1) + 1

    share1, share2 = split_secret(secret)

    files[0].write_text(str(share1))
    files[1].write_text(str(share2))
    files[2].write_text(hash_secret(secret))

    print("Secret sharing configured successfully.")


def verify_shared_secret(password_valid, face_valid,
                         directory=DATA_DIR):

    if not password_valid or not face_valid:
        return False

    try:
        share1 = int(
            (directory / "password_share.txt").read_text()
        )

        share2 = int(
            (directory / "face_share.txt").read_text()
        )

        expected = (
            directory / "secret_hash.txt"
        ).read_bytes().strip()

        secret = reconstruct_secret(share1, share2)

        return hmac.compare_digest(
            hash_secret(secret).encode(),
            expected
        )

    except (OSError, ValueError):
        return False


if __name__ == "__main__":
    setup_secret()
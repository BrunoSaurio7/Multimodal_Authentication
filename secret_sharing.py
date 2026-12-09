import hashlib
import hmac
import secrets
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
PRIME = 2**127 - 1

def hash_secret(secret):
    return hashlib.sha256(str(secret).encode()).hexdigest()

def split_secret(secret):
    slope = secrets.randbelow(PRIME)
    return (secret + slope) % PRIME, (secret + 2 * slope) % PRIME

def reconstruct_secret(share1, share2):
    if share1 is None or share2 is None:
        raise ValueError("Both shares are required")

    if not (0 <= share1 < PRIME and 0 <= share2 < PRIME):
        raise ValueError("Invalid share")

    return (2 * share1 - share2) % PRIME

def secret_files(directory):
    return (
        directory / "password_share.txt",
        directory / "face_share.txt",
        directory / "secret_hash.txt",
    )

def verify_shared_secret(password_valid, face_valid, directory=DATA_DIR):
    if not password_valid or not face_valid:
        return False

    password_file, face_file, hash_file = secret_files(directory)
    try:
        share1 = int(password_file.read_text(encoding="utf-8"))
        share2 = int(face_file.read_text(encoding="utf-8"))
        expected = hash_file.read_bytes().strip()
        secret = reconstruct_secret(share1, share2)
        return hmac.compare_digest(hash_secret(secret).encode(), expected)
    except (OSError, ValueError):
        return False

def setup_secret(directory=DATA_DIR):
    directory.mkdir(parents=True, exist_ok=True)
    password_file, face_file, hash_file = secret_files(directory)
    present = [file.exists() for file in (password_file, face_file, hash_file)]

    if any(present):
        if all(present) and verify_shared_secret(True, True, directory):
            print("Secret sharing already configured and verified.")
            return

        raise ValueError(
            "Incomplete or invalid secret sharing configuration. "
            "Move the existing share and hash files to a private backup "
            "directory and run setup again."
        )

    secret = secrets.randbelow(PRIME - 1) + 1
    share1, share2 = split_secret(secret)
    password_file.write_text(str(share1), encoding="utf-8")
    face_file.write_text(str(share2), encoding="utf-8")
    hash_file.write_text(hash_secret(secret), encoding="utf-8")

    print("Secret sharing configured successfully.")

if __name__ == "__main__":
    try:
        setup_secret()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
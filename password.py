import re
import hashlib
import secrets
import hmac

ITERATIONS = 600000

def is_strong_password(password: str) -> bool:
    if (len(password) >= 8
        and re.search(r"[A-Z]", password)
        and re.search(r"[a-z]", password)
        and re.search(r"\d", password)
        and re.search(r"[!@#$%^&*(),.?\":{}|<>]", password)):
        return True

    return False

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        ITERATIONS
    )

    return salt.hex() + ":" + hashed.hex()

def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, hashed = stored_hash.split(":")
        salt = bytes.fromhex(salt)

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt,
            ITERATIONS
        )

        return hmac.compare_digest(new_hash.hex(), hashed)

    except (ValueError, TypeError, AttributeError):
        return False

def change_password(old_password, new_password, stored_hash):
    if len(old_password) > 128 or len(new_password) > 128:
        return None

    if not verify_password(old_password, stored_hash):
        return None

    if not is_strong_password(new_password):
        return None

    return hash_password(new_password)
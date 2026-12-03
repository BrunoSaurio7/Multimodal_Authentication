from pathlib import Path
import logging

LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

logger = logging.getLogger("authentication")
logger.setLevel(logging.INFO)
logger.propagate = False

handler = logging.FileHandler(
    LOG_DIR / "authentication.log",
    encoding="utf-8"
)

handler.setFormatter(logging.Formatter(
    "%(asctime)s | %(message)s"
))

if not logger.handlers:
    logger.addHandler(handler)


def log_event(username, event, success):
    result = "SUCCESS" if success else "FAILED"

    logger.info(
        "%r | %s | %s",
        username[:32], event, result
    )


def authenticate_multimodal(password_valid, face_valid):
    return password_valid and face_valid
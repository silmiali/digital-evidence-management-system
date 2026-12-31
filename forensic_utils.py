
import hashlib
import os
from datetime import datetime, timezone


def calculate_sha256(file_path):
    """Generate SHA-256 hash of a file."""

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def verify_file_integrity(file_path, original_hash):
    """Compare current file hash with original hash."""

    if not os.path.isfile(file_path):
        return False

    current_hash = calculate_sha256(file_path)

    return current_hash.lower() == original_hash.lower()


def get_file_metadata(file_path):
    """Collect basic file metadata."""

    if not os.path.isfile(file_path):
        raise FileNotFoundError("Evidence file not found")

    stat = os.stat(file_path)

    return {
        "filename": os.path.basename(file_path),
        "file_size": stat.st_size,
        "file_extension": os.path.splitext(file_path)[1],
        "last_modified": datetime.fromtimestamp(
            stat.st_mtime, timezone.utc
        ).isoformat(),
        "sha256": calculate_sha256(file_path)
    }

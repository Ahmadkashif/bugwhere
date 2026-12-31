"""Bring photos in from a phone or a card."""
import hashlib
import shutil

KINDS = {".jpg", ".jpeg", ".heic", ".png"}


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def import_folder(folder, store, known):
    """Copy every new photo. Photos we already have are skipped."""
    added = []
    for path in sorted(folder.rglob("*")):
        if path.suffix.lower() in KINDS and fingerprint(path) not in known:
            shutil.copy2(path, store / path.name)
            added.append(path.name)
    return added

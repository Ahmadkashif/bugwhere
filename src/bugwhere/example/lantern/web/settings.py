"""Settings, read once when the program starts."""
import tomllib

DEFAULTS = {"port": 8080, "language": "en", "store": "photos.db"}


def load(path):
    with open(path, "rb") as f:
        return {**DEFAULTS, **tomllib.load(f)}

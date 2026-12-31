"""Make a smaller copy of a photo, for export and for mail."""
from PIL import Image

SIZES = {"smaller": 1600, "tiny": 640}


def shrink(source, target, size="smaller"):
    """Save a copy whose long side fits the chosen size."""
    photo = Image.open(source)
    longest = SIZES[size]
    scale = min(1, longest / max(photo.size))
    wide, tall = (round(n * scale) for n in photo.size)
    photo.resize((wide, tall)).save(target, quality=88)


def fits(photo, size):
    return max(photo.size) <= SIZES[size]

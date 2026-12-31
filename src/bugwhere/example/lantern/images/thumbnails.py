"""Small square previews for the album page."""
from PIL import Image

from .rotation import upright

SIDE = 320


def make_thumbnail(source, target):
    photo = upright(Image.open(source))
    edge = min(photo.size)
    left, top = (photo.width - edge) // 2, (photo.height - edge) // 2
    photo = photo.crop((left, top, left + edge, top + edge))
    photo.resize((SIDE, SIDE)).save(target, quality=82)


def clear_thumbnails(folder):
    for item in folder.glob("*.thumb.jpg"):
        item.unlink()

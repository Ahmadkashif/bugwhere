"""Export an album as one zip file."""
import pathlib
import tempfile
import zipfile

from ..images.shrink import shrink


def export_album(album, target, size="original"):
    """Write every picture of the album into a zip, in the original size or smaller."""
    with zipfile.ZipFile(target, "w") as out, tempfile.TemporaryDirectory() as work:
        for number, photo in enumerate(album.photos, 1):
            path = pathlib.Path(photo.path)
            if size != "original":
                copy = pathlib.Path(work, path.name)
                shrink(path, copy, size)
                path = copy
            out.write(path, f"{number:03} {path.name}")
    return target

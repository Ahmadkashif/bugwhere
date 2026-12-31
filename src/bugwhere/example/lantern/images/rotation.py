"""Cameras store a photo as the sensor saw it, plus a tag that says how it was held."""

TAG = 0x0112
TURNS = {3: 180, 6: 270, 8: 90}


def held(photo):
    return photo.getexif().get(TAG, 1)


def upright(photo):
    """Turn the picture so that up is up."""
    turn = TURNS.get(held(photo))
    return photo.rotate(turn, expand=True) if turn else photo
